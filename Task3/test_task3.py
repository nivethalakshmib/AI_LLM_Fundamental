import io
import json
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
import task3
from evaluate import main
client = TestClient(task3.app)

def upload(name='resume.txt', data=b'Python FastAPI SQL'):
    return client.post('/extract', files={'file':(name,io.BytesIO(data))})

def test_success(monkeypatch):
    async def mock(text,prompt): return '{"skills":["Python","SQL"]}'
    monkeypatch.setattr(task3,'gemini_extract',mock)
    r=upload(); assert r.status_code==200
    assert r.json()=={'skills':['python','sql'],'prompt_version':'improved'}

def test_invalid_json_then_success(monkeypatch):
    attempts=[]
    async def mock(text,prompt):
        attempts.append(1)
        return '{broken' if len(attempts)==1 else '{"skills":["python"]}'
    monkeypatch.setattr(task3,'gemini_extract',mock)
    r=upload(); assert r.status_code==200 and len(attempts)==2

def test_invalid_json_twice(monkeypatch):
    async def mock(text,prompt): return '{broken'
    monkeypatch.setattr(task3,'gemini_extract',mock)
    r=upload(); assert r.status_code==502
    assert r.json()['detail']=='Gemini returned invalid JSON after retry.'

def test_empty_file():
    r=upload(data=b''); assert r.status_code==400
    assert r.json()['detail']=='Resume file is empty.'

def test_wrong_type():
    r=upload(name='resume.pdf'); assert r.status_code==400
    assert r.json()['detail']=='Only .txt resumes are supported for this evaluation endpoint.'

def test_evaluation():
    r=main(); assert r['resumes']==8
    assert r['baseline']['tp']==32 and r['improved']['tp']==38
    assert r['improved']['precision']>r['baseline']['precision']
    assert r['improved']['recall']>r['baseline']['recall']

def test_bad_schema():
    with pytest.raises(ValueError): task3.parse_skills('{"skills":"python"}')

def test_oversize():
    assert upload(data=b'x'*(1024*1024+1)).status_code==413


def test_missing_key(monkeypatch):
    monkeypatch.delenv('GEMINI_API_KEY',raising=False)
    assert upload().status_code==503