# Resume Match Analyzer API

A practical FastAPI + Gemini project that compares a candidate resume against a job description and returns a structured score, skills gap, token usage and estimated cost. Supports pasted resume text and PDF/TXT uploads (5 MB max).

## Project structure
- `Task1.py`: API and AI integration
- `requirements.txt`: dependencies
- `.env.example`: configuration template
- `sample_resume.txt`: fictional candidate for testing
- `sample_job.txt`: sample job description
- `tests/test_Task1.py`: offline validation tests
- `OUTPUT.md`: example response, clearly marked illustrative

## Run locally
1. Create a virtual environment: `python -m venv .venv`
2. Activate it: macOS/Linux `source .venv/bin/activate`; Windows `.venv\Scripts\activate`
3. Install: `pip install -r requirements.txt`
4. Copy `.env.example` to `.env` and set `GEMINI_API_KEY` to your own key. Never commit `.env`.
5. Start: `uvicorn app:app --reload`
6. Open `http://127.0.0.1:8000/docs` and try **POST /analyze**.

## Example request
```bash
curl -X POST http://127.0.0.1:8000/analyze -F "job_description=Backend engineer with Python, FastAPI, REST APIs, Docker, Kubernetes and AWS Lambda" -F "resume_file=@sample_resume.txt"
```

## Test
Run `pytest -q`. Tests use no external AI service. A successful real analysis requires a valid Gemini API key, network access and model availability. The AI score is subjective, not a verified hiring decision. Estimated cost uses configurable example USD rates per million input/output tokens; update these rates to match your actual model and billing tier. Token counts are read from the Gemini response.

## Security notes
No secrets are committed. Uploaded files are processed in memory, not persisted. Add authentication, rate limiting, privacy controls and monitoring before production deployment. Do not upload private candidate data without permission.

## HTTP responses
- `200`: structured analysis, usage and estimated cost
- `400`: empty job description, missing resume, invalid extension or empty file
- `413`: file over 5 MB or oversized text
- `422`: unreadable/corrupted PDF or invalid UTF-8 text
- `503`: API key not configured
- `502`: Gemini provider error or invalid structured output
FastAPI automatically exposes interactive API examples at `/docs` and schema at `/openapi.json`. `GET /health` returns `{"status":"ok"}` without exposing secrets.