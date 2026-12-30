# Task 1: Analyzer API - illustrative response (not live tested)

`POST /analyze -> 200 OK`

```json
{
  "candidate_name": "Jane Doe",
  "score": 78,
  "matched_skills": [
    "Python",
    "FastAPI",
    "REST APIs",
    "Docker"
  ],
  "missing_skills": [
    "Kubernetes",
    "AWS Lambda"
  ],
  "reasoning": "Strong backend Python and FastAPI experience; Kubernetes and AWS Lambda are not evidenced in the resume.",
  "token_usage": {
    "prompt_tokens": 420,
    "completion_tokens": 110,
    "total_tokens": 530
  },
  "estimated_cost_usd": 0.000401
}
```
The 78 score and token counts are illustrative. The cost is calculated using the example rates in `.env.example` (420 × 0.30 + 110 × 2.50) / 1,000,000 = 0.000401 USD. Live results vary.