# Task 4 | Resume Analyzer: README, Demo, and Review

## Purpose
A FastAPI resume-to-job comparison demonstration using **Google Gemini** in live mode. It returns candidate name, job-fit score (0–100), evidenced matching skills, missing job skills and an explanation. **This is a decision-support prototype, not a hiring decision engine.**

## Architecture
Client (Swagger UI / curl) -> FastAPI `POST /analyze` -> upload and input validation -> PDF/TXT text extraction -> Gemini structured JSON response -> Pydantic schema validation -> JSON response. `GET /health` reports demo mode.

For a reproducible presentation, `DEMO_MODE=true` uses a **clearly labeled fixed example** only when both bundled sample inputs match. It does not contact Gemini. Live mode calls Gemini; results will vary.

## Setup (PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env privately or set $env:GEMINI_API_KEY = "YOUR_PRIVATE_KEY"
$env:DEMO_MODE = "true"
uvicorn app:app --reload
```
For live mode: set `DEMO_MODE=false` and a valid `GEMINI_API_KEY`. `app.py` loads `.env` automatically with `python-dotenv`. Never commit your real key.

Open http://127.0.0.1:8000/docs, select `POST /analyze`, use the bundled `sample_resume.txt` and `sample_job.txt` contents. In demo mode the result is deterministic.

## Example curl
```bash
curl -X POST http://127.0.0.1:8000/analyze -F "job_description=Backend Developer: Python, FastAPI, SQL, Docker required." -F "resume_file=@sample_resume.txt"
```
Expected HTTP 200 **only in demo mode with the bundled sample**:
```json
{"candidate_name":"Asha Rao","score":78,"matched_skills":["Python","FastAPI","SQL"],"missing_skills":["Docker"],"reasoning":"The resume explicitly mentions Python, FastAPI and SQL. Docker is required by the job description but is not evidenced in the resume."}
```
The score of 78 is an illustrative fixture, not a measured model result.

## Failure demonstration
```bash
curl -i -X POST http://127.0.0.1:8000/analyze -F "job_description=Python" -F "resume_file=@empty.txt"
```
Expected: HTTP 400 `{"detail":"Resume file is empty."}` (create an empty `empty.txt` first). Unsupported extensions return HTTP 400; files over 5 MB return HTTP 413.

## Tests
```powershell
pytest -q
```
Tests verify health, deterministic sample output, empty file, unsupported file and rejection of arbitrary demo inputs.

## Limitations and fairness
- LLM scoring is subjective and may be incorrect, inconsistent or based on incomplete resume evidence. The fixed demo score is not a validated assessment.
- PDF extraction works for selectable text; scanned PDFs require OCR, which is not included. 5 MB file limit.
- Avoid collecting protected attributes. Do not infer age, gender, race, disability, religion, or other protected traits. Exclude them from scoring; use consistent job-related criteria and human review.
- Validate against a diverse, consented dataset and compare false-positive/false-negative rates before any real hiring use. Do not use the score as the sole decision criterion.
- Do not publish actual resumes, credentials, or private candidate data.

## Trainer Q&A
**Can it be wrong?** Yes. Missing context, extraction failures, ambiguous wording, and model variability can produce wrong skills or scores. Check against the original resume and job criteria.

**How do you stop bias?** You cannot guarantee zero bias. Restrict evaluation to evidenced job skills, remove protected attributes, audit outputs across groups with consent and safeguards, document disparities, and require human oversight.

## Five-minute demo
1. 0:00–0:45 purpose, architecture, README, and demo-vs-live mode.
2. 0:45–1:30 start server, open `/docs`.
3. 1:30–3:00 upload `sample_resume.txt`, enter job description, show structured output, score and reasoning.
4. 3:00–3:45 show empty file failure (HTTP 400).
5. 3:45–4:30 limitations, fairness, Q&A.
6. 4:30–5:00 show repository and merged PR **only after actually publishing and merging**.

## PR / repo submission
- Create GitHub repo and push code. Do not commit `.env` or actual resume data.
- Create a feature branch, update documentation/tests, open a pull request, request review and merge **after review**.
- Record real repository URL and merged PR URL in `SUBMISSION.md`. Do not claim merged until GitHub confirms it.
- Record an actual 5-minute screen capture while demonstrating the running service. A supplied sample walkthrough video is **not** a recording of your desktop or a live Gemini request.

## Related reference files
`task1_reference.py` (Gemini structured analysis), `task2_reference.py` (retry/timeout/batch), `task3_reference.py` (skill extraction evaluation). These are supplied references, not executed as part of the Task 4 demo.
