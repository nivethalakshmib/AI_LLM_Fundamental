import json
import os
import re
from pathlib import Path
from fastapi import FastAPI, File, HTTPException, UploadFile
from pydantic import BaseModel

SKILLS = ('python','fastapi','sql','docker','git','pandas','numpy','aws','linux','pytest','java','react','tensorflow','scikit-learn','azure','mongodb')
BASE_PROMPT = 'Extract technical skills from this resume. Return JSON with key skills as a list.'
IMPROVED_PROMPT = ('Extract only skills explicitly evidenced in the resume. Normalize case and aliases; '
                   'do not infer missing skills or add related technologies. Return valid JSON '
                   'with exactly one key, skills, containing a list of unique canonical skill names.')
app = FastAPI(title='Task 3 - Gemini Skill Extraction Evaluation')

class Extraction(BaseModel):
    skills: list[str]
    prompt_version: str

def parse_skills(raw: str) -> list[str]:
    try:
        data = json.loads(raw)
        if not isinstance(data, dict) or not isinstance(data.get('skills'), list):
            raise ValueError('skills must be a list')
        if not all(isinstance(x, str) for x in data['skills']):
            raise ValueError('skills entries must be strings')
        return sorted(set(x.strip().lower() for x in data['skills'] if x.strip()))
    except (ValueError, TypeError) as exc:
        raise ValueError('Invalid LLM JSON: expected {"skills": ["..."]}') from exc

async def gemini_extract(text: str, prompt: str) -> str:
    """Real Gemini API call. Tests replace this function with deterministic mocks."""
    if not os.getenv('GEMINI_API_KEY'):
        raise RuntimeError('GEMINI_API_KEY is not configured')
    from google import genai
    from google.genai import types
    client = genai.Client(api_key=os.environ['GEMINI_API_KEY'])
    try:
        response = await client.aio.models.generate_content(
            model=os.getenv('GEMINI_MODEL', 'gemini-2.5-flash'),
            contents=text,
            config=types.GenerateContentConfig(system_instruction=prompt, response_mime_type='application/json'),
        )
        return response.text or ''
    finally:
        await client.aio.aclose()

@app.post('/extract', response_model=Extraction)
async def extract(file: UploadFile = File(...), improved: bool = True):
    if not (file.filename or '').lower().endswith('.txt'):
        raise HTTPException(status_code=400, detail='Only .txt resumes are supported for this evaluation endpoint.')
    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail='Resume file is empty.')
    if len(data) > 1024 * 1024:
        raise HTTPException(status_code=413, detail='Resume exceeds 1 MB.')
    try:
        text = data.decode('utf-8')
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail='Resume must be UTF-8 text.')
    prompt = IMPROVED_PROMPT if improved else BASE_PROMPT
    for attempt in range(2):
        try:
            raw = await gemini_extract(text, prompt)
            skills = parse_skills(raw)
            return Extraction(skills=skills, prompt_version='improved' if improved else 'baseline')
        except ValueError:
            if attempt == 1:
                raise HTTPException(status_code=502, detail='Gemini returned invalid JSON after retry.')
        except RuntimeError as exc:
            raise HTTPException(status_code=503, detail=str(exc))
    raise HTTPException(status_code=502, detail='Invalid response')

def evaluate(gold: list[dict], predictions: dict[str, list[str]]) -> dict:
    tp = fp = fn = exact = 0
    differences = []
    for row in gold:
        expected = set(row['expected_skills'])
        predicted = set(predictions[row['id']])
        tp += len(expected & predicted)
        fp += len(predicted - expected)
        fn += len(expected - predicted)
        exact += expected == predicted
        differences.append(100 * (len(predicted & expected) / len(expected)))
    return {'precision': round(tp / (tp + fp), 4) if tp + fp else 0,
            'recall': round(tp / (tp + fn), 4) if tp + fn else 0,
            'exact_match_accuracy': round(exact / len(gold), 4),
            'average_score': round(sum(differences) / len(differences), 2),
            'tp': tp, 'fp': fp, 'fn': fn}

if __name__ == '__main__':
    import uvicorn
    uvicorn.run('task3:app', host='127.0.0.1', port=8000)