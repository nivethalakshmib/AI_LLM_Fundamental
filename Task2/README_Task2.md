# Task 2: Resume Analyzer API | Error Handling and Timeouts

A FastAPI resume-analysis service with Gemini LLM calls, retry handling, timeout protection, token and file limits, request-ID logging, and an optional concurrent batch endpoint.

## Files
- `Task2_Resume_Analyzer.py`: API implementation (adapted from the supplied Task2.py)
- `test_failure_cases.py`: five deterministic failure-case tests using simulated LLM failures; no live API calls
- `requirements.txt`: Python dependencies
- `Task2_Failure_Cases_Output.docx`: submission table and expected results

## Setup (PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:GEMINI_API_KEY = "AQ.Ab8RN6KsqaCs5TJFYxcz1UgQ0DL1pEK9r-Mce54EOQHC30xqOA"
python .\Task2.py
uvicorn Task2_Resume_Analyzer:app --reload
```
Open http://127.0.0.1:8000/docs to test the API. Never commit a real API key.

## Endpoints
- `GET /health`: health and key-configuration status
- `POST /analyze`: form fields `job_description` and either `resume_text` or `resume_file` (.txt/.pdf)
- `POST /analyze-batch`: form fields `job_description` and multiple `resume_files`; concurrency limit 3

## Limits and behavior
- LLM timeout: 10 seconds per attempt
- Retries: 2 total attempts, 1.5-second pause between failures
- Resume token maximum: 4000; excess returns HTTP 413
- File maximum: 5 MB; supported `.txt` and `.pdf`
- Timeout/rate limit: HTTP 503; malformed LLM JSON: HTTP 502
- Every response includes `X-Request-ID`; logs include request IDs

## Test five failure cases
```powershell
python -m unittest -v test_failure_cases.py
```
The tests simulate timeout, rate limit, invalid JSON, 4001-token resume, and unsupported `.docx` file. They assert exact status and response message. These are controlled test scenarios, not evidence of live Gemini outages. Run against your installed dependencies before publishing results as verified.

## Example request
```powershell
curl.exe -X POST "http://127.0.0.1:8000/analyze" -F "job_description=Python FastAPI developer" -F "resume_text=Jane Doe: Python, FastAPI, SQL"
```
A live successful response depends on the model and cannot be guaranteed to match a fixed score.

## GitHub upload
```powershell
git init
git add Task2_Resume_Analyzer.py test_failure_cases.py requirements.txt README_Task2.md Task2_Failure_Cases_Output.docx
git commit -m "Add Task 2 API error handling and failure tests"
```
Create a GitHub repository and add its remote before `git push -u origin main`. Keep `.env`, keys, and local virtual environments out of Git.

## Gemini SDK
Uses `google-genai`, async `client.aio.models.generate_content`, JSON output mode, and `gemini-2.5-flash`. Cost fields default to zero rather than assuming an OpenAI price; update pricing for billing estimates.