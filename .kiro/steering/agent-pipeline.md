---
description: Agent input/output contracts, pipeline flow, token budgets, and modification guidelines
inclusion: fileMatch
fileMatchPattern: "**/agents/**,**/main.py,**/mcp_server.py"
---

# Agent Pipeline

## Pipeline Flow

```
Upload → Ingestion Agent → Diagnosis Agent → Transformation Agent
                                                      ↓
                                               Profile Agent
                                            (updates steering.md)
```

The `/upload-and-process` endpoint chains Ingestion → Diagnosis → Profile update in a single request. Transformation is triggered separately when the user selects a profile.

## Agent Contracts

### Ingestion Agent
- **Input**: `UploadFile | URL string | text string` (exactly one)
- **Output**: `IngestionResult`
- **Bedrock**: No — runs locally
- **Key fields**: `document_id`, `title`, `sections: list[Section]`, `raw_text`, `source_type`, `word_count`
- **Validation**: Raises HTTP 400 if no input provided, HTTP 422 if content is unreadable

### Diagnosis Agent
- **Input**: `IngestionResult`
- **Output**: `DiagnosisResult`
- **Bedrock**: Yes — single call with accessibility auditor system prompt
- **Key fields**: `overall_score` (0-100), `issues: list[Issue]`, `severity_summary`, `readability`
- **Validation**: Raises HTTP 400 if fewer than 10 words, HTTP 502 if Bedrock fails
- **Token budget**: Sends first 4 sections (300 chars each) + first 2000 chars of raw text. Max response tokens: 2500.

### Transformation Agent
- **Input**: `IngestionResult` (original content), `profile` string, `DiagnosisResult`
- **Output**: `TransformationResult`
- **Bedrock**: Yes — single call with profile-specific system prompt
- **Key fields**: `transformed_sections`, `accessibility_score_before/after`, `transformations_applied`, `style_recommendations`
- **CRITICAL**: Always uses the ORIGINAL `IngestionResult`, never a previous transformation's output
- **Token budget**: Sends first 4 sections (300 chars each). Max response tokens: 2000 (3000 for screen_reader).
- **Fallback**: If JSON parsing fails, returns a minimal valid result instead of crashing

### Profile Agent
- **Input**: `scan_result` dict + `profile` string
- **Output**: `tuple[list[TraceEntry], SteeringData]`
- **Bedrock**: No — file I/O only
- **Side effect**: Writes updated `.kiro/steering.md`

## Modifying Agent Logic

When changing any agent:
1. Verify the output Pydantic model still matches what downstream consumers expect
2. Keep trace entries for all significant steps (the Insights screen depends on them)
3. If changing Bedrock prompts, test with both short and long documents
4. If changing token budgets, ensure responses don't get truncated (check the `_extract_json` repair logic)

## Bedrock Response Parsing

Both Diagnosis and Transformation agents include `_extract_json()` helpers that:
1. Strip markdown code fences (Claude sometimes wraps JSON despite instructions)
2. Find the first `{` if there's preamble text
3. Attempt to repair truncated JSON by closing unclosed braces/brackets
4. Strip trailing commas and fix unbalanced quotes

This is defensive — Bedrock responses are not always clean JSON.
