"""Five deterministic failure scenarios. Run: python -m unittest -v test_failure_cases.py"""
import asyncio
import importlib.util
import json
import unittest
from pathlib import Path
from unittest.mock import patch
from fastapi import HTTPException
from google.genai import errors

spec = importlib.util.spec_from_file_location('analyzer', Path(__file__).with_name('Task2_Resume_Analyzer.py'))
app = importlib.util.module_from_spec(spec)
spec.loader.exec_module(app)

class FakeCompletions:
    def __init__(self, failure):
        self.failure = failure
        self.calls = 0
    async def generate_content(self, **kwargs):
        self.calls += 1
        if self.failure == 'timeout':
            raise asyncio.TimeoutError()
        if self.failure == 'rate_limit':
            raise errors.ClientError(429, {'error': {'message': 'rate limit'}})
        return type('Response', (), {'text': '{invalid json'})()

class FailureTests(unittest.TestCase):
    def test_01_timeout_503(self):
        self.check_llm('timeout', 503, 'The AI analysis service timed out after retrying. Please try again shortly.')
    def test_02_rate_limit_503(self):
        self.check_llm('rate_limit', 503, 'The AI service is temporarily busy (rate limit reached). Please wait a moment and retry.')
    def test_03_invalid_json_502(self):
        self.check_llm('invalid_json', 502, 'The AI service returned an unreadable response format. Please retry your request.')
    def check_llm(self, failure, expected_status, expected_message):
        completions = FakeCompletions(failure)
        client = type('Client', (), {'aio': type('Async', (), {'models': completions})()})()
        async def run():
            with patch.object(app.asyncio, 'sleep', return_value=None):
                return await app.call_llm_with_retry(client, 'system', 'user', 'test-request')
        with self.assertRaises(HTTPException) as cm:
            asyncio.run(run())
        self.assertEqual(cm.exception.status_code, expected_status)
        self.assertEqual(cm.exception.detail, expected_message)
        self.assertEqual(completions.calls, 2)
    def test_04_token_limit_413(self):
        class NeverCalled: pass
        with patch.object(app, 'count_tokens', return_value=4001):
            with self.assertRaises(HTTPException) as cm:
                asyncio.run(app.analyze_single_resume_text(NeverCalled(), 'job', 'resume', 'test-request'))
        self.assertEqual(cm.exception.status_code, 413)
        self.assertEqual(cm.exception.detail, 'Resume is too long (4001 tokens). Maximum allowed limit is 4000 tokens.')
    def test_05_unsupported_file_400(self):
        file = type('File', (), {'filename': 'resume.docx'})()
        with self.assertRaises(HTTPException) as cm:
            app.extract_text_from_upload(file, b'test')
        self.assertEqual(cm.exception.status_code, 400)
        self.assertEqual(cm.exception.detail, "Unsupported file type '.docx'. Allowed types: .pdf, .txt")

if __name__ == '__main__':
    unittest.main(verbosity=2)