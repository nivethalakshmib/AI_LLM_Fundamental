# Task 3: Tests and Evaluation (Gemini Skill Extraction)

FastAPI + Gemini project for resume skill extraction and reproducible evaluation. **The reported metrics are from synthetic, deterministic mock predictions, not measured Gemini performance.** The example values 0.91/0.84 and 0.93/0.89 in the assignment are illustrative, not claimed results.

## Project files
- `task3.py`: `/extract` API, improved prompt, JSON validation and retry, Gemini async integration.
- `test_task3.py`: TestClient + mocked LLM tests (success, invalid JSON then success, invalid JSON twice, empty file, wrong type, and more).
- `golden_resumes.json`: eight **synthetic** named resume records with five expected skills each (no personal data).
- `evaluate.py`: precision, recall, exact-match accuracy, average score, and difference across two deterministic runs.
- `results.json`: exact reproducible evaluation output.
- `Task3_Output.docx`: separate output report.

## Setup (PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python evaluate.py
pytest -v --cov=task3 --cov=evaluate --cov-report=term-missing
$env:GEMINI_API_KEY = "AQ.Ab8RN6KsqaCs5TJFYxcz1UgQ0DL1pEK9r-Mce54EOQHC30xqOA"
python .\Task3.py
uvicorn task3:app --reload
```

Go to http://127.0.0.1:8000/docs. Upload a `.txt` resume to `POST /extract`; `improved=true` selects the improved prompt. `GEMINI_MODEL` defaults to `gemini-2.5-flash`. A live request uses Gemini and may produce different results.

## Evaluation methodology
- Precision = TP/(TP+FP); recall = TP/(TP+FN).
- Exact-match accuracy = resumes with exact skill-set match / 8.
- Score per resume = 100 * correctly extracted expected skills / total expected skills; average score difference = improved mean minus baseline mean.
- Mock predictions are deliberately constructed to show the effect of reducing omitted skills and hallucinated skills; they do not validate actual prompt effectiveness. For real measurement, run the same 8 inputs through both Gemini prompts, save raw outputs and evaluate them against the gold labels.
- Coverage percentage depends on the local test environment; run the command above to obtain the real value.
## GitHub
Upload the project files and the Word report. Do not commit `.env`, keys, `.venv`, or credentials. Use `git add .`, `git commit -m "Task 3 Gemini skill extraction evaluation"`, and push to your repository.