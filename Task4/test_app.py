import os
from pathlib import Path
from fastapi.testclient import TestClient
import app
c=TestClient(app.app)
ROOT=Path(__file__).parent

def test_health(monkeypatch):
 monkeypatch.setenv('DEMO_MODE','true')
 assert c.get('/health').json()=={'status':'ok','demo_mode':True}
def test_demo_success(monkeypatch):
 monkeypatch.setenv('DEMO_MODE','true')
 r=c.post('/analyze',data={'job_description':(ROOT/'sample_job.txt').read_text()},files={'resume_file':('sample_resume.txt',(ROOT/'sample_resume.txt').read_bytes(),'text/plain')})
 assert r.status_code==200 and r.json()==app.DEMO.model_dump()
def test_empty_file():
 r=c.post('/analyze',data={'job_description':'Python'},files={'resume_file':('empty.txt',b'')})
 assert r.status_code==400 and r.json()['detail']=='Resume file is empty.'
def test_wrong_type():
 r=c.post('/analyze',data={'job_description':'Python'},files={'resume_file':('resume.docx',b'hello')})
 assert r.status_code==400 and r.json()['detail']=='Only PDF and TXT files are supported.'
def test_demo_other_resume(monkeypatch):
 monkeypatch.setenv('DEMO_MODE','true')
 r=c.post('/analyze',data={'job_description':(ROOT/'sample_job.txt').read_text()},files={'resume_file':('resume.txt',b'Another candidate')})
 assert r.status_code==400
