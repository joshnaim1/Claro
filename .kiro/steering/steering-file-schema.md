---
description: Schema, update rules, and backward-compatibility guidelines for the .kiro/steering.md persistence file
inclusion: fileMatch
fileMatchPattern: "**/steering.md,**/profile.py,**/models.py"
---

# Steering File Schema

The `.kiro/steering.md` file is Claro's persistence layer. It stores user preferences, learning history, and session context in a structured markdown format that Bedrock reads on every transformation call.

## Schema Rules

1. **Never remove fields** — only add new ones. The steering file schema must stay backward-compatible.
2. **Field format** is `- Key: Value` under markdown H2 sections.
3. **List fields** use Python list syntax: `['item1', 'item2']` or `[]` for empty.
4. **Boolean fields** use lowercase: `true` or `false`.
5. The Profile Agent (`backend/agents/profile.py`) owns all reads and writes to this file.

## Current Schema

```markdown
# Claro Steering File

## Primary Disability
- Type: {dyslexia|low_vision|cognitive_adhd|screen_reader}
- Severity: {mild|moderate|severe}

## Preferences
- Font: {font family string}
- Size: {CSS size, e.g. "16px"}
- Spacing: {line-height number, e.g. "1.6"}
- Max Sentence Length: {e.g. "15 words"}
- Highlights: {true|false}

## Learning History
- Documents Scanned: {integer}
- Last Scan: {ISO-8601 timestamp or "never"}
- Avg Score Improvement: {float}
- Preferred Transformations: {Python list of strings}
- Skipped Transformations: {Python list of strings}

## Session Context
- Common Doc Type: {lecture notes|supplemental reading|syllabus|lab report|unknown}
- Subject: {subject string}
- Avg Length: {short|medium|long|unknown}
- Output Format: {structured}
```

## How It Gets Updated

The Profile Agent updates the steering file after each transformation:
1. Increments `Documents Scanned`
2. Updates `Last Scan` to current timestamp
3. Recalculates `Avg Score Improvement` as a running average
4. Appends new items to `Preferred Transformations` (deduped)
5. Infers `Subject`, `Common Doc Type`, and `Avg Length` from document metadata
6. Updates `Primary Disability` and `Preferences` to match the selected profile

## Adding New Fields

When adding a new field to the steering file:
1. Add the field to the `SteeringData` Pydantic model in `backend/models.py` with a default value
2. Add parsing logic in `_parse_steering_markdown()` in `backend/agents/profile.py`
3. Add serialization in `_steering_to_markdown()` in `backend/agents/profile.py`
4. Use `Optional` typing with a sensible default so existing steering files parse without error
