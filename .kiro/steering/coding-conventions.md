---
description: Code style rules, naming conventions, and architectural patterns for the Claro project
inclusion: auto
---

# Coding Conventions

## Project Structure

```
backend/
  agents/           # One file per agent — ingestion.py, diagnosis.py, transformation.py, profile.py
  bedrock_client.py # ALL Bedrock calls go through here — never call boto3 directly from agents
  models.py         # ALL Pydantic models — shared across agents, store, and API
  store.py          # In-memory document store (singleton)
  main.py           # FastAPI app — route handlers only, no business logic
  mcp_server.py     # MCP server — tool definitions only, reuses agent modules
  demo_data.py      # Pre-built demo documents for hackathon demos

frontend/
  src/
    components/     # Reusable UI components (FileDropZone, ScoreGauge, Sidebar, etc.)
    pages/          # Route-level screens (UploadScreen, DiagnosisScreen, etc.)
    hooks/          # Custom React hooks (useApi, useTrace)
    utils/          # Shared utilities (constants, documentContext, traceStore)
```

## Backend Conventions

### Agent Output Contracts
Each agent returns a typed Pydantic model. When modifying agent logic, always ensure the output format matches what downstream agents expect:
- `ingest()` → `IngestionResult` (consumed by Diagnosis and Transformation agents)
- `diagnose()` → `DiagnosisResult` (consumed by Transformation agent and frontend)
- `transform()` → `TransformationResult` (consumed by frontend and Profile agent)
- `update_steering()` → `tuple[list[TraceEntry], SteeringData]`

### Bedrock Client
- All Bedrock API calls MUST go through `bedrock_client.call_bedrock()`
- Model ID is `us.anthropic.claude-sonnet-4-5-20250929-v1:0` — do not change this
- The client has retry-once logic built in — agents should not add their own retry
- Temperature is 0.3, max tokens default is 4096

### Trace Logging
Every agent produces `TraceEntry` objects with: agent name, action description, ISO-8601 timestamp, and human-friendly elapsed time. Always include trace entries for key steps so the Insights screen can display the full pipeline.

### Error Handling
- Agents raise `HTTPException` for client errors (400, 422) and service errors (502)
- Bedrock failures raise `BedrockError` which agents catch and convert to HTTP 502
- JSON parse failures from Bedrock responses should return a minimal valid result (not crash) — see transformation.py for the pattern

### No Database
Storage is in-memory only (`store.py` singleton). User preferences persist in `.kiro/steering.md`. Do not introduce a database.

### No Auth
There is no authentication or authorization. Do not add auth middleware.

## Frontend Conventions

### State Management
- Use `DocumentContext` (React Context) for cross-screen state — document ID, ingestion/diagnosis data, transformation cache
- No Redux, no Zustand, no external state libraries
- Local component state with `useState` for UI-only concerns

### Styling
- Tailwind CSS utility classes only — no CSS modules, no styled-components
- Dark theme: background `#0f172a`, text `#f8fafc`, borders `#2a2a2a`
- Brand colors defined in `frontend/src/utils/constants.js` (BRAND, COLORS, SEVERITY_COLORS)
- All color values should reference constants, not hardcoded hex in components

### API Calls
- Use the `useApi` hook for all backend requests
- API base URL is `http://localhost:8000` (defined in constants.js)
- The hook handles loading state, error state, and fetch wrapping

### Component Patterns
- Pages are in `src/pages/`, reusable components in `src/components/`
- Pages receive data via React Router `location.state` with `DocumentContext` as fallback
- Components should be functional components with hooks — no class components

## Shared Logic Rules

The MCP server and FastAPI app MUST stay independent entry points. Shared logic lives in `backend/agents/`, not in `main.py` or `mcp_server.py`. If you need a utility used by both, put it in the appropriate agent module or create a new module in `backend/`.
