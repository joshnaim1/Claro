---
description: Project overview, tech stack, architecture, API endpoints, and how to run Claro
inclusion: auto
---

# Claro — Document Accessibility Platform

## What This Project Does

Claro helps students with disabilities access inaccessible academic documents. Students upload a document (PDF, pasted text, or URL), select a disability profile, and receive an instantly transformed accessible version. The system learns user preferences over time via a steering file.

## Architecture

Four specialized AI agents form a pipeline. Each agent has a single responsibility:

1. **Ingestion Agent** (`backend/agents/ingestion.py`) — Extracts text from PDFs (pdfplumber), URLs (requests + BeautifulSoup), or raw text. No Bedrock calls. Produces `IngestionResult`.
2. **Diagnosis Agent** (`backend/agents/diagnosis.py`) — Sends extracted content to Bedrock for accessibility analysis. Returns scored report with issues, severity summary, and readability stats. Produces `DiagnosisResult`.
3. **Transformation Agent** (`backend/agents/transformation.py`) — Rewrites content using profile-specific Bedrock prompts for one of four disability profiles. Produces `TransformationResult`.
4. **Profile Agent** (`backend/agents/profile.py`) — Manages the `.kiro/steering.md` file. Reads, parses, and updates user preferences and learning history. No Bedrock calls.

Key architectural decisions:
- Diagnosis is decoupled from transformation so the same diagnosis serves all four profiles without redundant Bedrock calls.
- The steering file (`.kiro/steering.md`) is the persistence layer — no database. Bedrock reads it on every transformation call.
- The MCP server (`backend/mcp_server.py`) wraps the same agent modules the FastAPI app uses — zero code duplication.
- Profile caching: once a document is transformed for a profile, switching profiles loads instantly from the frontend cache.

## Tech Stack

### Backend
- Python 3.11+
- FastAPI (REST API, CORS configured for localhost:3000 and localhost:5173)
- pdfplumber (PDF text extraction)
- boto3 (Amazon Bedrock client)
- requests + BeautifulSoup4 (URL content extraction)
- FastMCP (MCP server, stdio transport)
- Pydantic v2 (all data models)

### Frontend
- React 19 (Vite, dev server on port 5173)
- Tailwind CSS v4 (dark theme, utility classes)
- React Router v7 (client-side routing)
- React Context for state management (`DocumentContext`)
- No external UI component library

### AI / Cloud
- Amazon Bedrock with Claude Sonnet
- Model ID: `us.anthropic.claude-sonnet-4-5-20250929-v1:0`
- Region: `us-east-1`
- All Bedrock calls go through `backend/bedrock_client.py`

## Running the Project

### Backend
```bash
cd backend
pip install -r requirements.txt
python main.py
# Runs on http://localhost:8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
# Runs on http://localhost:5173
```

### MCP Server
The MCP server is configured in `.kiro/settings/mcp.json` and runs via stdio transport. It exposes four tools: `diagnose_accessibility`, `transform_document`, `diagnose_pdf`, and `list_disability_profiles`.

## Disability Profiles

| Profile | Key | Font | Size | Spacing |
|---------|-----|------|------|---------|
| Dyslexia | `dyslexia` | OpenDyslexic | 16px | 1.8 |
| Low Vision | `low_vision` | system-ui | 22px | 2.0 |
| Cognitive/ADHD | `cognitive_adhd` | system-ui | 16px | 1.6 |
| Screen Reader | `screen_reader` | system-ui | 16px | 1.5 |

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/upload` | Ingestion only |
| POST | `/diagnose` | Diagnosis only (needs document_id) |
| POST | `/transform` | Transformation only (needs document_id + profile) |
| POST | `/upload-and-process` | Chained: Ingestion → Diagnosis → Profile update |
| GET | `/steering` | Read steering file (raw + parsed) |
| PUT | `/steering` | Write raw markdown to steering file |
| POST | `/steering/reset` | Reset steering to defaults |

## Frontend Routes

| Path | Screen | Purpose |
|------|--------|---------|
| `/` | UploadScreen | File upload, URL input, or text paste |
| `/scan/:id` | DiagnosisScreen | Accessibility score and issue breakdown |
| `/transform/:id` | TransformationScreen | Profile selection and transformed output |
| `/insights` | InsightsScreen | Agent trace log and session analytics |
