import asyncio
import io
import json
import logging
import os
import time
import uuid
from typing import List, Optional
import tiktoken
from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile, status
from google import genai
from google.genai import types, errors
from pydantic import BaseModel, Field
from pypdf import PdfReader

load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")

MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024 # 5 MB
ALLOWED_EXTENSIONS = {".pdf", ".txt"}
MODEL_NAME = "gemini-2.5-flash"

MAX_RESUME_TOKENS = 4000
LLM_TIMEOUT_SECONDS = 10.0
MAX_RETRIES = 2 # 1 initial attempt + 1 retry
RETRY_DELAY_SECONDS = 1.5

BATCH_CONCURRENCY_LIMIT = 3

INPUT_COST_PER_1M = 0.0 # Set from current Gemini pricing if cost tracking is needed
OUTPUT_COST_PER_1M = 0.0 # No fixed pricing assumption

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | request_id=%(request_id)s | %(message)s",
)
logger = logging.getLogger("analyzer_api")


class RequestIdFilter(logging.Filter):
    def __init__(self, request_id: str = "system"):
        super().__init__()
        self.request_id = request_id

    def filter(self, record: logging.LogRecord) -> bool:
        if not hasattr(record, "request_id"):
            record.request_id = self.request_id
        return True


logger.addFilter(RequestIdFilter())

app = FastAPI(
    title="Resume Analyzer API (Task 2 + Bonus Batch)",
    description="Includes LLM timeouts, retries, token limits, request-ID logging, and concurrent batch analysis.",
    version="2.1.0",
)


@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    request.state.request_id = request_id
    start = time.perf_counter()

    logger.info(
        f"Incoming request: {request.method} {request.url.path}",
        extra={"request_id": request_id},
    )

    response = await call_next(request)
    elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
    response.headers["X-Request-ID"] = request_id

    logger.info(
        f"Completed {request.method} {request.url.path} -> {response.status_code} ({elapsed_ms} ms)",
        extra={"request_id": request_id},
    )
    return response


class TokenUsage(BaseModel):
    prompt_tokens: int = Field(..., json_schema_extra={"example": 420})
    completion_tokens: int = Field(..., json_schema_extra={"example": 110})
    total_tokens: int = Field(..., json_schema_extra={"example": 530})


class AnalyzeResponse(BaseModel):
    request_id: str = Field(
        ..., json_schema_extra={"example": "c3f9a1b2-4d5e-6789-abcd-0123456789ef"}
    )
    candidate_name: str = Field(..., json_schema_extra={"example": "Jane Doe"})
    score: int = Field(..., ge=0, le=100, json_schema_extra={"example": 78})
    matched_skills: List[str] = Field(
        ..., json_schema_extra={"example": ["Python", "FastAPI", "REST APIs", "Docker"]}
    )
    missing_skills: List[str] = Field(
        ..., json_schema_extra={"example": ["Kubernetes", "AWS Lambda"]}
    )
    reasoning: str = Field(
        ...,
        json_schema_extra={
            "example": "Strong backend Python and FastAPI experience; missing Kubernetes and AWS Lambda."
        },
    )
    token_usage: TokenUsage
    estimated_cost_usd: float = Field(..., json_schema_extra={"example": 0.000129})


class BatchItemResult(BaseModel):
    filename: str
    status: str = Field(..., json_schema_extra={"example": "success"})
    status_code: int = Field(..., json_schema_extra={"example": 200})
    result: Optional[AnalyzeResponse] = None
    error: Optional[str] = None


class BatchAnalyzeResponse(BaseModel):
    request_id: str
    concurrency_limit: int = Field(
        ..., json_schema_extra={"example": BATCH_CONCURRENCY_LIMIT}
    )
    total_files: int
    succeeded: int
    failed: int
    results: List[BatchItemResult]


class HealthResponse(BaseModel):
    status: str = Field(..., json_schema_extra={"example": "ok"})
    api_key_configured: bool = Field(..., json_schema_extra={"example": True})

def count_tokens(text: str, model: str = MODEL_NAME) -> int:
    try:
        encoding = tiktoken.encoding_for_model(model)
    except KeyError:
        encoding = tiktoken.get_encoding("cl100k_base")
    return len(encoding.encode(text))


def extract_text_from_upload(file: UploadFile, file_bytes: bytes) -> str:
    filename = (file.filename or "").lower()
    ext = os.path.splitext(filename)[1]

    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{ext}'. Allowed types: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )

    if len(file_bytes) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )

    if len(file_bytes) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File size exceeds the maximum limit of {MAX_FILE_SIZE_BYTES // (1024 * 1024)} MB.",
        )

    if ext == ".txt":
        try:
            return file_bytes.decode("utf-8")
        except UnicodeDecodeError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="TXT file must be valid UTF-8 text.",
            )

    if ext == ".pdf":
        try:
            reader = PdfReader(io.BytesIO(file_bytes))
            text = "\n".join(page.extract_text() or "" for page in reader.pages).strip()
            if not text:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="Could not extract readable text from the PDF file.",
                )
            return text
        except HTTPException:
            raise
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or corrupted PDF file.",
            )

    return ""


def calculate_cost(prompt_tokens: int, completion_tokens: int) -> float:
    input_cost = (prompt_tokens / 1_000_000) * INPUT_COST_PER_1M
    output_cost = (completion_tokens / 1_000_000) * OUTPUT_COST_PER_1M
    return round(input_cost + output_cost, 6)


async def call_llm_with_retry(
    client: genai.Client,
    system_prompt: str,
    user_prompt: str,
    request_id: str,
):
    """Async LLM call with timeout and retry on timeout, rate limit, or invalid JSON."""
    last_error_status = status.HTTP_502_BAD_GATEWAY
    last_error_message = "The AI service returned an unexpected error. Please try again later."

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            logger.info(
                f"LLM call attempt {attempt}/{MAX_RETRIES} (timeout={LLM_TIMEOUT_SECONDS}s)",
                extra={"request_id": request_id},
            )
            completion = await asyncio.wait_for(
                client.aio.models.generate_content(
                    model=MODEL_NAME,
                    contents=user_prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=system_prompt,
                        response_mime_type="application/json",
                        temperature=0.2,
                    ),
                ),
                timeout=LLM_TIMEOUT_SECONDS,
            )
            raw_content = completion.text or ""
            parsed = json.loads(raw_content)
            required_keys = {
                "candidate_name",
                "score",
                "matched_skills",
                "missing_skills",
                "reasoning",
            }
            if not required_keys.issubset(parsed.keys()):
                raise json.JSONDecodeError("Missing required keys in JSON", raw_content, 0)

            return parsed, completion.usage_metadata

        except (asyncio.TimeoutError, TimeoutError):
            logger.warning(f"LLM timeout on attempt {attempt}/{MAX_RETRIES}", extra={"request_id": request_id})
            last_error_status = status.HTTP_503_SERVICE_UNAVAILABLE
            last_error_message = "The AI analysis service timed out after retrying. Please try again shortly."
        except errors.APIError as exc:
            logger.warning(f"Gemini API error {exc.code} on attempt {attempt}/{MAX_RETRIES}", extra={"request_id": request_id})
            if exc.code == 429:
                last_error_status = status.HTTP_503_SERVICE_UNAVAILABLE
                last_error_message = "The AI service is temporarily busy (rate limit reached). Please wait a moment and retry."
            elif exc.code in (500, 502, 503, 504):
                last_error_status = status.HTTP_503_SERVICE_UNAVAILABLE
                last_error_message = "The AI service is temporarily unavailable. Please retry shortly."
            else:
                last_error_status = status.HTTP_502_BAD_GATEWAY
                last_error_message = "The AI service could not process the request. Please try again."
        except json.JSONDecodeError:
            logger.warning(
                f"LLM returned invalid JSON on attempt {attempt}/{MAX_RETRIES}",
                extra={"request_id": request_id},
            )
            last_error_status = status.HTTP_502_BAD_GATEWAY
            last_error_message = (
                "The AI service returned an unreadable response format. Please retry your request."
            )

        except Exception:
            logger.exception(
                f"Unexpected LLM error on attempt {attempt}/{MAX_RETRIES}",
                extra={"request_id": request_id},
            )
            last_error_status = status.HTTP_502_BAD_GATEWAY
            last_error_message = (
                "We encountered an error while communicating with the AI service. Please try again."
            )

        if attempt < MAX_RETRIES:
            await asyncio.sleep(RETRY_DELAY_SECONDS)

    raise HTTPException(status_code=last_error_status, detail=last_error_message)


async def analyze_single_resume_text(
    client: genai.Client,
    job_description: str,
    resume_text: str,
    request_id: str,
) -> AnalyzeResponse:
    resume_token_count = count_tokens(resume_text)
    logger.info(
        f"Resume token count: {resume_token_count} (limit={MAX_RESUME_TOKENS})",
        extra={"request_id": request_id},
    )
    if resume_token_count > MAX_RESUME_TOKENS:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=(
                f"Resume is too long ({resume_token_count} tokens). "
                f"Maximum allowed limit is {MAX_RESUME_TOKENS} tokens."
            ),
        )

    system_prompt = (
        "You are an expert technical recruiter. Compare the candidate's resume against the "
        "job description. Respond ONLY with a valid JSON object containing exactly these keys:\n"
        "- candidate_name (string)\n"
        "- score (integer 0 to 100)\n"
        "- matched_skills (list of strings)\n"
        "- missing_skills (list of strings)\n"
        "- reasoning (string, concise explanation of the score)"
    )
    user_prompt = f"JOB DESCRIPTION:\n{job_description}\n\nRESUME:\n{resume_text}"

    parsed, usage = await call_llm_with_retry(
        client=client,
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        request_id=request_id,
    )

    prompt_tokens = (usage.prompt_token_count or 0)
    completion_tokens = (usage.candidates_token_count or 0)
    total_tokens = (usage.total_token_count or 0)

    return AnalyzeResponse(
        request_id=request_id,
        candidate_name=parsed.get("candidate_name", "Unknown"),
        score=int(parsed.get("score", 0)),
        matched_skills=parsed.get("matched_skills", []),
        missing_skills=parsed.get("missing_skills", []),
        reasoning=parsed.get("reasoning", ""),
        token_usage=TokenUsage(
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
        ),
        estimated_cost_usd=calculate_cost(prompt_tokens, completion_tokens),
    )

@app.get("/health", response_model=HealthResponse, tags=["System"])
def health_check():
    return HealthResponse(status="ok", api_key_configured=bool(API_KEY))


@app.post("/analyze", response_model=AnalyzeResponse, tags=["Analyzer"])
async def analyze_resume(
    request: Request,
    job_description: str = Form(..., description="Target job description text."),
    resume_text: Optional[str] = Form(None, description="Raw resume text."),
    resume_file: Optional[UploadFile] = File(None, description="Resume file (.pdf or .txt)."),
):
    request_id = request.state.request_id

    if not API_KEY:
        logger.error("Gemini API key missing in environment", extra={"request_id": request_id})
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Server configuration error: API key is missing.",
        )

    if not job_description.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="job_description cannot be empty.",
        )

    if not resume_file and (not resume_text or not resume_text.strip()):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please provide either a resume_file (.pdf/.txt) or resume_text.",
        )

    if resume_file:
        file_bytes = await resume_file.read()
        final_resume_text = extract_text_from_upload(resume_file, file_bytes)
    else:
        final_resume_text = resume_text.strip()

    client = genai.Client(api_key=API_KEY)
    return await analyze_single_resume_text(
        client=client,
        job_description=job_description,
        resume_text=final_resume_text,
        request_id=request_id,
    )


@app.post("/analyze-batch", response_model=BatchAnalyzeResponse, tags=["Bonus"])
async def analyze_batch(
    request: Request,
    job_description: str = Form(..., description="Target job description text."),
    resume_files: List[UploadFile] = File(..., description="Multiple resume files (.pdf or .txt)."),
):
    """Bonus Challenge: Analyzes multiple resumes concurrently with a concurrency limit."""
    request_id = request.state.request_id

    if not API_KEY:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Server configuration error: API key is missing.",
        )

    if not job_description.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="job_description cannot be empty.",
        )

    if not resume_files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please upload at least one resume file.",
        )

    client = genai.Client(api_key=API_KEY)
    semaphore = asyncio.Semaphore(BATCH_CONCURRENCY_LIMIT)

    async def process_one(upload: UploadFile) -> BatchItemResult:
        item_request_id = f"{request_id}:{upload.filename}"
        async with semaphore:
            try:
                file_bytes = await upload.read()
                text = extract_text_from_upload(upload, file_bytes)
                analysis = await analyze_single_resume_text(
                    client=client,
                    job_description=job_description,
                    resume_text=text,
                    request_id=item_request_id,
                )
                return BatchItemResult(
                    filename=upload.filename or "unknown",
                    status="success",
                    status_code=200,
                    result=analysis,
                )
            except HTTPException as exc:
                return BatchItemResult(
                    filename=upload.filename or "unknown",
                    status="error",
                    status_code=exc.status_code,
                    error=str(exc.detail),
                )
    results = await asyncio.gather(*(process_one(f) for f in resume_files))
    succeeded = sum(1 for r in results if r.status == "success")
    failed = len(results) - succeeded

    return BatchAnalyzeResponse(
        request_id=request_id,
        concurrency_limit=BATCH_CONCURRENCY_LIMIT,
        total_files=len(results),
        succeeded=succeeded,
        failed=failed,
        results=results,
    )