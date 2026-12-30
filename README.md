# Resume Match Analyzer | Tasks 1–4

**Python • FastAPI • Google Gemini • Resume Screening • Testing & Evaluation**

A four-part training project that demonstrates resume-to-job matching, resilient LLM API handling, skill-extraction evaluation, and a documented trainer demo. The implementation uses **Google Gemini**, not OpenAI. It is a learning and decision-support prototype, **not an automated hiring decision system**.

> **Important:** The four tasks were developed as related exercises with separate API implementations. They are not automatically one deployed application. Use the appropriate entry point for each task. Example scores and simulated evaluation metrics must not be presented as measured live Gemini performance.

## Project overview

| Task | Topic | Deliverable |
|---|---|---|
| **Task 1** | Resume match analysis | Gemini-powered `/analyze` API, candidate score, matched/missing skills, reasoning, token usage and estimated cost |
| **Task 2** | Error handling and timeouts | Timeouts, retries, rate-limit and invalid-JSON handling, token/file limits, request-ID logs and batch endpoint |
| **Task 3** | Tests and evaluation | `TestClient` tests with mocked LLM, eight synthetic golden resume records, precision/recall, prompt comparison and coverage command |
| **Task 4** | README and demo | Documented Gemini demo API, example requests, `.env.example`, fairness/limitations, trainer Q&A and demo walkthrough |

## Architecture

```text
Resume (.txt / .pdf) + Job description
                  |
             FastAPI endpoint
                  |
       Validate type, size and text
                  |
        Google Gemini (google-genai)
                  |
      Parse and validate structured JSON
                  |
 Candidate name • Score (0–100) • Matched skills
 Missing skills • Evidence-based reasoning
```

Task 2 adds request IDs, retry and timeout controls. Task 3 evaluates skill-extraction predictions against labeled synthetic examples. Task 4 supports a **deterministic demonstration mode** for its bundled sample input, clearly separate from live Gemini responses.

## Suggested repository layout

```text
resume-match-analyzer/
├── README.md
├── Task1/
│   └── task1.py
├── Task2/
│   ├── Task2_Resume_Analyzer.py
│   ├── test_failure_cases.py
│   └── requirements.txt
├── Task3/
│   ├── task3.py
│   ├── test_task3.py
│   ├── evaluate.py
│   ├── golden_resumes.json
│   └── results.json
├── Task4/
│   ├── app.py
│   ├── test_app.py
│   ├── sample_resume.txt
│   ├── sample_job.txt
│   ├── .env.example
│   ├── requirements.txt
│   └── SUBMISSION.md
└── docs/
    ├── Task2_Failure_Cases_Output.docx
    ├── Task3_Output.docx
    └── Task4_Output.docx
```

*The tree is a recommended GitHub organization. Rename or move files to match your actual repository. Task 1's original source was named `Task1 6.py`; its filename can be normalized to `task1.py` when uploading.*

## Requirements

- Python 3.10+ recommended
- FastAPI, Uvicorn, `python-multipart`, Pydantic
- `google-genai` for Gemini API calls
- `pypdf` for PDF reading, `python-dotenv` for local configuration
- `pytest`, `httpx` and optionally `pytest-cov` for tests
- Task 2 also uses `tiktoken`; token counting is an approximation for Gemini, not provider-reported Gemini tokens

Install the dependencies in the relevant task folder:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

For Task 1, if no requirements file is present:

```powershell
pip install fastapi uvicorn python-multipart pydantic pypdf python-dotenv google-genai
```

## Gemini API setup

Create an API key in Google AI Studio and keep it private. For PowerShell:

```powershell
$env:GEMINI_API_KEY = "AQ.Ab8RN6KsqaCs5TJFYxcz1UgQ0DL1pEK9r-Mce54EOQHC30xqOA"
$env:GEMINI_MODEL = "gemini-2.5-flash"
```

For Task 4, copy `.env.example` to `.env` and replace the sample key, or set the environment variable directly. **Never upload `.env`, real API keys, private resumes, or virtual environments to GitHub.**

Suggested `.gitignore`:

```gitignore
.env
.venv/
__pycache__/
.pytest_cache/
.coverage
htmlcov/
*.pyc
```

## Task 1 | Resume matching

**Purpose:** Compare a resume with a job description using Gemini and return structured analysis.

**Inputs:** `job_description` and either `resume_text` or `resume_file` (`.txt` or `.pdf`).

**Output fields:** `candidate_name`, `score`, `matched_skills`, `missing_skills`, `reasoning`, `token_usage` and `estimated_cost_usd`.

Run from the Task 1 directory after naming the source `task1.py`:

```powershell
uvicorn task1:app --reload
```

Open `http://127.0.0.1:8000/docs` and use `POST /analyze`.

Task 1 validates the job description (up to 12,000 characters), resume text (up to 20,000 characters), and uploaded files (up to 5 MB). Its configurable token prices are **example assumptions**, not guaranteed Gemini billing rates.

## Task 2 | Error handling and timeouts

**Purpose:** Handle service failures without exposing internal exceptions.

- Timeout: **10 seconds** per LLM attempt
- Attempts: **2 total**, with **1.5 seconds** between attempts
- Timeout and rate limit: **HTTP 503**
- Invalid LLM JSON: **HTTP 502**
- Resume over **4,000 estimated tokens**: **HTTP 413**
- Upload limit: **5 MB**, PDF/TXT supported
- Request ID included in logs and `X-Request-ID` response header
- Bonus endpoint: `POST /analyze-batch`, concurrency limit **3**

Run from Task 2:

```powershell
uvicorn Task2_Resume_Analyzer:app --reload
python -m unittest -v test_failure_cases.py
```

The failure-case harness covers simulated timeout, rate limit, invalid JSON, token limit, and unsupported file type. These are controlled tests, not live Gemini outages.

## Task 3 | Tests, evaluation and prompt improvement

**Purpose:** Test API behavior and compare skill-extraction predictions with an eight-resume **synthetic** golden set.

Test scenarios include successful extraction, invalid JSON then success, repeated invalid JSON, empty file, wrong file type, invalid schema, oversized file, missing key and evaluation calculations.

Run from Task 3:

```powershell
python evaluate.py
pytest -q
pytest -v --cov=task3 --cov=evaluate --cov-report=term-missing
uvicorn task3:app --reload
```

`POST /extract` accepts `.txt` files in this evaluation exercise; `improved=true` selects the improved prompt.

### Reproducible mocked evaluation (not live Gemini measurements)

| Metric | Baseline | Improved |
|---|---:|---:|
| Precision | 0.8889 | 0.9744 |
| Recall | 0.8000 | 0.9500 |
| Exact-match accuracy | 0.0% | 62.5% |
| Average score | 80.00 | 95.00 |
| True positives | 32 | 38 |
| False positives | 4 | 1 |
| False negatives | 8 | 2 |

**Average score difference: +15.00 points.** The previously supplied figures `0.91 / 0.84 → 0.93 / 0.89` were assignment examples, **not observed results**. The mock test suite previously reported **9 passed**. The coverage percentage must be obtained by running the coverage command locally.

**Definitions:** Precision = TP / (TP + FP); recall = TP / (TP + FN); exact-match accuracy = resumes with exactly matching skill sets / 8.

**Prompt change:** Ask for skills explicitly evidenced by the resume, normalize names, prohibit inferred or related skills, and require strict JSON. To establish real-world improvement, run **both prompts against the same eight labeled resumes using live Gemini**, save the predictions and evaluate them.

## Task 4 | README, demo and review

Task 4 includes a dedicated FastAPI demo application (`app.py`), sample resume and job description, structured score and reasoning, and an empty-file error case.

Start from Task 4:

```powershell
$env:DEMO_MODE = "true"
uvicorn app:app --reload
```

`DEMO_MODE=true` produces a **fixed, clearly illustrative** response only for the bundled sample inputs. To call Gemini instead:

```powershell
$env:DEMO_MODE = "false"
$env:GEMINI_API_KEY = "AQ.Ab8RN6KsqaCs5TJFYxcz1UgQ0DL1pEK9r-Mce54EOQHC30xqOA"
uvicorn app:app --reload
```

### Example curl request

Run in a terminal from the Task 4 directory with the server running:

```bash
curl -X POST "http://127.0.0.1:8000/analyze" \
  -F "job_description=Python, FastAPI, SQL, Docker developer" \
  -F "resume_file=@sample_resume.txt"
```

### Illustrative output (fixed demo fixture)

```json
{
  "candidate_name": "Asha Rao",
  "score": 78,
  "matched_skills": ["Python", "FastAPI", "SQL"],
  "missing_skills": ["Docker"],
  "reasoning": "The resume explicitly mentions Python, FastAPI and SQL. Docker is required by the job description but is not evidenced in the resume."
}
```

**Failure case:** Upload an empty `.txt` file to receive **HTTP 400** with `{"detail": "Resume file is empty."}`.

The Task 4 mock/demo test suite previously reported **5 passed**. A live Gemini response may differ from the fixture.

## Five-minute trainer demo plan

1. **0:00–0:45:** Introduce purpose, architecture, README, and demo versus live mode.
2. **0:45–1:30:** Start FastAPI and open Swagger UI (`/docs`).
3. **1:30–3:00:** Upload the sample resume, show candidate name, score, matched/missing skills and reasoning.
4. **3:00–3:45:** Upload an empty file and show HTTP 400.
5. **3:45–4:30:** Explain limitations, fairness and trainer Q&A.
6. **4:30–5:00:** Show the GitHub repository and merged PR **only after the PR has actually been merged**.

A **56-second simulated walkthrough video** was created as a supplementary example. It is **not an actual desktop recording or live Gemini session**. For a required screen recording, capture the running application and real interactions on your own machine.

## Limitations and fairness

- LLM-generated skills and scores can be incorrect, incomplete, inconsistent or unsupported by the original resume.
- PDF extraction may miss scanned or complex-layout content; the model may infer skills that are not stated.
- The numerical score is not calibrated as a probability of job success and must **never** be the sole basis for a hiring decision.
- Avoid using protected or sensitive characteristics in scoring. Use consistent job-related criteria and human review.
- Audit outcomes and error rates across relevant groups using appropriately consented data and privacy safeguards.
- Do not commit confidential resumes or expose API keys in logs, screenshots, demos or Git history.

### Trainer Q&A

**Can it be wrong?** Yes. Resume parsing, ambiguous wording, model hallucination, and scoring inconsistency can lead to mistakes. Validate against source documents and have a human reviewer confirm the result.

**How do you stop bias?** Bias cannot be guaranteed to disappear. Limit the assessment to evidenced job-related criteria, exclude protected attributes, measure disparities on consented evaluation data, document findings and retain human oversight.

## GitHub and pull request submission

1. Create a GitHub repository and add the four task folders and this `README.md`.
2. Create a feature branch, commit changes and push it.
3. Open a pull request to the main branch.
4. Request review, address feedback, and merge **after approval**.
5. Copy the actual repository and merged PR URLs into the submission form.
6. Present the demo to the trainer and attach an actual screen recording if required.
**Submission status:** Repository URL **not provided**; merged PR URL **not provided**; trainer presentation **not confirmed**; actual desktop screen recording **not captured**. Do not invent these links or claim these steps are complete.