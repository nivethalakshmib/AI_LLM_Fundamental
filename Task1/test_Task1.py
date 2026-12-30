from fastapi.testclient import TestClient

from Task1 import app

client = TestClient(app)


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_empty_description():
    response = client.post(
        "/analyze", data={"job_description": " ", "resume_text": "Jane Doe"}
    )
    assert response.status_code == 400


def test_missing_resume():
    response = client.post("/analyze", data={"job_description": "Python developer"})
    assert response.status_code == 400


def test_invalid_extension():
    response = client.post(
        "/analyze",
        data={"job_description": "Python"},
        files={"resume_file": ("resume.exe", b"hello")},
    )
    assert response.status_code == 400


def test_oversize_file():
    response = client.post(
        "/analyze",
        data={"job_description": "Python"},
        files={"resume_file": ("resume.txt", b"x" * (5 * 1024 * 1024 + 1))},
    )
    assert response.status_code == 413
