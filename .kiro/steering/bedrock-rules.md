---
description: Amazon Bedrock model configuration, call patterns, prompt engineering rules, and token budgets
inclusion: fileMatch
fileMatchPattern: "**/bedrock_client.py,**/diagnosis.py,**/transformation.py"
---

# Bedrock Integration Rules

## Model Configuration

- **Model ID**: `us.anthropic.claude-sonnet-4-5-20250929-v1:0` — do not change this
- **Region**: `us-east-1`
- **Temperature**: 0.3 (low for consistent, structured output)
- **Read timeout**: 120 seconds (long transformations need this)
- **Connect timeout**: 10 seconds
- **Retry strategy**: One automatic retry on `ClientError` or `ReadTimeoutError`, then raise `BedrockError`

## Call Pattern

All Bedrock calls go through `bedrock_client.call_bedrock()`:

```python
from bedrock_client import BedrockError, call_bedrock

try:
    response = call_bedrock(
        system_prompt="...",
        user_message="...",
        max_tokens=2500,
    )
except BedrockError as exc:
    # Handle — typically raise HTTPException(502)
```

Never call `boto3` or `bedrock_client.converse()` directly from agent code.

## Prompt Engineering

- System prompts define the agent's role and output format
- User messages contain the document content
- Always end system prompts with explicit JSON schema instructions
- Always include "Respond with ONLY valid JSON" — Claude still sometimes wraps in markdown fences
- Keep input content capped (4 sections, 300 chars each + 2000 chars raw text) to stay within token limits

## Token Budgets

| Agent | Input cap | Max response tokens |
|-------|-----------|-------------------|
| Diagnosis | 4 sections × 400 chars + 2000 chars raw | 2500 |
| Transformation | 4 sections × 300 chars | 2000 (3000 for screen_reader) |

## Adding a New Bedrock-Powered Agent

1. Import `call_bedrock` and `BedrockError` from `bedrock_client`
2. Write a system prompt with explicit JSON output schema
3. Cap input content to avoid token overflow
4. Use `_extract_json()` to clean the response before `json.loads()`
5. Handle `BedrockError` by raising HTTP 502
6. Handle `json.JSONDecodeError` with a fallback result or HTTP 500
