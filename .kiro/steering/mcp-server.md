---
description: MCP server architecture, available tools, configuration, and guidelines for adding new tools
inclusion: fileMatch
fileMatchPattern: "**/mcp_server.py,**/mcp.json"
---

# MCP Server

## Overview

The Claro MCP server (`backend/mcp_server.py`) exposes the same accessibility agents as MCP tools, allowing Kiro or any MCP-compatible client to diagnose and transform documents directly from chat.

## Tools

| Tool | Description |
|------|-------------|
| `diagnose_accessibility` | Analyze text for accessibility barriers. Returns score and issues. |
| `transform_document` | Transform text for a disability profile. Returns accessible version. |
| `diagnose_pdf` | Analyze a PDF file (extracts text first, then diagnoses). |
| `list_disability_profiles` | List available profiles and what each one does. |

## Architecture Rule

The MCP server and FastAPI app are independent entry points. They both import from `backend/agents/`. Shared logic MUST live in agent modules, not in `main.py` or `mcp_server.py`.

```
main.py ──────┐
              ├──→ agents/ingestion.py
              ├──→ agents/diagnosis.py
              ├──→ agents/transformation.py
              └──→ agents/profile.py
mcp_server.py ─┘
```

## Configuration

MCP config lives at `.kiro/settings/mcp.json`. The server runs via stdio transport. Auto-approved tools: `diagnose_accessibility` and `transform_document`.

## Adding a New MCP Tool

1. Add the tool function in `mcp_server.py` with the `@mcp.tool()` decorator
2. Reuse existing agent logic from `backend/agents/` — do not duplicate
3. Format the return value as a human-readable string (MCP tools return text, not JSON)
4. Handle errors gracefully — return an error string, don't raise exceptions
5. Update auto-approve list in `.kiro/settings/mcp.json` if the tool is safe for auto-approval
