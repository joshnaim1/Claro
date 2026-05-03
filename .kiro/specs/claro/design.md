# Design Document: Claro

## Overview

Claro is a document accessibility platform for college students with disabilities. It accepts documents (PDF, URL, pasted text), diagnoses accessibility barriers using AI, and transforms content according to four disability profiles — all within a dark-themed React + FastAPI web application.

The system follows a four-agent architecture where each agent is a standalone Python function with a clear responsibility:

1. **Ingestion Agent** — Extracts text from PDFs (pdfplumber), URLs (requests + BeautifulSoup), or raw text. No AI calls.
2. **Diagnosis Agent** — Analyzes extracted content via Amazon Bedrock (`client.converse()`) to identify accessibility barriers and produce a scored report.
3. **Transformation Agent** — Rewrites content via Bedrock using profile-specific system prompts for one of four disability profiles.
4. **Profile Agent** — Manages the `.kiro/steering.md` file for preferences, learning history, and session context.

Every agent returns a `trace` array for the real-time agent trace sidebar. The frontend is a React 18 SPA with Tailwind CSS (dark theme only), communicating with the FastAPI backend over REST. No authentication, no database — state lives in-memory and in the steering file.

### Key Design Decisions

- **Bedrock Converse API over InvokeModel**: The Converse API provides a model-agnostic interface with structured message passing, making it straightforward to swap models later. We use `anthropic.claude-sonnet-4-5` in `us-east-1`.
- **Steering file as markdown**: A `.kiro/steering.md` file acts as the persistence layer. This avoids database setup while providing human-readable state that the hackathon judges can inspect.
- **In-memory session state**: Document content, diagnosis results, and transformation results are held in a Python dict keyed by session/document ID. This is sufficient for a single-user demo.
- **No streaming**: Responses are returned as complete JSON. The trace sidebar animates entries client-side with staggered delays to simulate real-time feel.
- **TraceEntry dual time fields**: Each trace entry carries both a formal `timestamp` (ISO-8601) for logging/ordering and a human-friendly `elapsed` field (e.g., "1.2s") for the sidebar display. This avoids client-side time math.

### Build Priority Order

Implementation follows this strict priority:

1. **Backend agents working** — All four agents return correct JSON. Bedrock calls succeed with retry.
2. **Frontend screens rendering** — Upload, Diagnosis, Transformation, and Insights screens display data.
3. **Trace sidebar animating** — Staggered entry animation on Diagnosis and Transformation screens.
4. **Steering file updating visibly** — Insights screen shows steering file changes with highlighted diffs.

## Architecture

### System Architecture Diagram

```mermaid
graph TB
    subgraph Frontend["Frontend (React 18 + Tailwind)"]
        US[Upload Screen /]
        DS[Diagnosis Screen /scan/:id]
        TS[Transformation Screen /transform/:id]
        IS[Insights Screen /insights]
        Sidebar[Fixed Nav Sidebar]
        TraceSidebar[Agent Trace Sidebar]
    end

    subgraph Backend["Backend (FastAPI + uvicorn)"]
        API[FastAPI Router]
        
        subgraph Agents
            A1[Ingestion Agent]
            A2[Diagnosis Agent]
            A3[Transformation Agent]
            A4[Profile Agent]
        end
        
        Store[In-Memory Store]
        SF[Steering File .kiro/steering.md]
    end

    subgraph External["External Services"]
        Bedrock[Amazon Bedrock us-east-1]
        Claude[Claude Sonnet 4]
    end

    US -->|POST /upload, /upload-and-process| API
    DS -->|POST /diagnose| API
    TS -->|POST /transform| API
    IS -->|GET /steering| API

    API --> A1
    API --> A2
    API --> A3
    API --> A4

    A1 -->|pdfplumber, requests+BS4| Store
    A2 -->|client.converse()| Bedrock
    A3 -->|client.converse()| Bedrock
    A4 --> SF
    Bedrock --> Claude
```

### Request Flow

```mermaid
sequenceDiagram
    participant U as User
    participant FE as Frontend
    participant API as FastAPI
    participant A1 as Ingestion Agent
    participant A2 as Diagnosis Agent
    participant A3 as Transformation Agent
    participant A4 as Profile Agent
    participant B as Bedrock
    participant SF as Steering File

    U->>FE: Upload PDF + select profile
    FE->>API: POST /upload-and-process
    API->>A1: extract(file)
    A1-->>API: Structured JSON + trace
    API->>A2: diagnose(content)
    A2->>B: client.converse() with diagnosis prompt
    B-->>A2: Diagnosis response
    A2-->>API: Diagnosis report + trace
    API->>A4: update_steering(scan_result)
    A4->>SF: Write updated steering.md
    API-->>FE: Combined ingestion + diagnosis response
    FE-->>U: Show Diagnosis Screen

    U->>FE: Click Transform / Switch profile
    FE->>API: POST /transform {profile, content}
    API->>A3: transform(content, profile)
    A3->>B: client.converse() with profile system prompt
    B-->>A3: Transformed content
    A3-->>API: Transformation result + trace
    API-->>FE: Transformed content + scores
    FE-->>U: Show Transformation Screen
```

### Project Structure

```
claro/
├── backend/
│   ├── main.py                  # FastAPI app, CORS, routes
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── ingestion.py         # Agent 1: PDF/URL/text extraction
│   │   ├── diagnosis.py         # Agent 2: Bedrock accessibility analysis
│   │   ├── transformation.py    # Agent 3: Bedrock profile transformation
│   │   └── profile.py           # Agent 4: Steering file management
│   ├── models.py                # Pydantic request/response models
│   ├── bedrock_client.py        # Shared Bedrock client with retry
│   ├── store.py                 # In-memory document/session store
│   ├── demo_data.py             # Pre-built demo documents
│   └── requirements.txt
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── App.jsx              # Router + layout shell
│   │   ├── components/
│   │   │   ├── Sidebar.jsx      # Fixed nav sidebar
│   │   │   ├── TraceSidebar.jsx # Collapsible agent trace panel
│   │   │   ├── ScoreGauge.jsx   # Animated 0-100 score gauge
│   │   │   ├── ProfileSelector.jsx
│   │   │   ├── FileDropZone.jsx
│   │   │   ├── IssueBadge.jsx
│   │   │   └── SteeringDisplay.jsx
│   │   ├── pages/
│   │   │   ├── UploadScreen.jsx
│   │   │   ├── DiagnosisScreen.jsx
│   │   │   ├── TransformationScreen.jsx
│   │   │   └── InsightsScreen.jsx
│   │   ├── hooks/
│   │   │   ├── useApi.js        # Fetch wrapper
│   │   │   └── useTrace.js      # Trace animation state
│   │   ├── utils/
│   │   │   └── constants.js     # Colors, routes, profile configs
│   │   └── index.jsx
│   ├── tailwind.config.js
│   └── package.json
└── .kiro/
    ├── steering.md              # Runtime steering file
    └── specs/claro/             # Spec documents
```

## Components and Interfaces

### Backend Components

#### 1. FastAPI Application (`main.py`)

The entry point configures CORS for localhost frontend connections and registers all route handlers.

```python
# Endpoint signatures
@app.post("/upload")           # PDF upload → Ingestion Agent
@app.post("/diagnose")         # Content → Diagnosis Agent (Bedrock)
@app.post("/transform")        # Content + Profile → Transformation Agent (Bedrock)
@app.get("/steering")          # Read steering file
@app.put("/steering")          # Update steering file
@app.post("/upload-and-process")  # Chain: Ingestion → Diagnosis
```

CORS is configured to allow all origins on localhost (ports 3000, 5173, etc.) for development.

#### 2. Ingestion Agent (`agents/ingestion.py`)

Accepts three input types and normalizes them into Structured JSON.

```python
def ingest(file: UploadFile | None, url: str | None, text: str | None) -> IngestionResult:
    """
    Extract content from PDF (pdfplumber), URL (requests+BS4), or raw text.
    Returns IngestionResult with title, sections, raw_text, metadata, and trace.
    No Bedrock calls.
    """
```

- **PDF path**: Uses `pdfplumber.open()` on the uploaded file bytes, iterates pages, extracts text per page, attempts table extraction.
- **URL path**: Uses `requests.get()` with a 10-second timeout, parses with `BeautifulSoup(html, 'html.parser')`, extracts `<p>`, `<h1>`–`<h6>`, `<li>`, `<table>` elements.
- **Text path**: Splits on double newlines to create sections, uses first line as title.

#### 3. Diagnosis Agent (`agents/diagnosis.py`)

Sends extracted content to Bedrock for accessibility analysis.

```python
def diagnose(content: IngestionResult) -> DiagnosisResult:
    """
    Analyze content via Bedrock client.converse() for accessibility barriers.
    Returns scored report with issues categorized by severity.
    System prompt instructs Claude to act as an accessibility auditor.
    """
```

The system prompt instructs Claude to:
- Identify accessibility barriers across all four disability profiles
- Score each issue by severity (critical/high/medium/low)
- Calculate an overall accessibility score (0-100)
- Compute readability statistics (reading level, avg sentence length, avg word length)
- Return structured JSON matching the `DiagnosisResult` schema

#### 4. Transformation Agent (`agents/transformation.py`)

Rewrites content using profile-specific system prompts.

```python
def transform(content: IngestionResult, profile: str, diagnosis: DiagnosisResult) -> TransformationResult:
    """
    Transform content via Bedrock client.converse() using profile-specific rules.
    Each profile has a distinct system prompt defining transformation rules.
    Returns transformed sections, new score, applied transformations, and trace.
    """
```

Profile-specific system prompts:

| Profile | Key Transformation Rules |
|---------|------------------------|
| Dyslexia | Max 15 words/sentence, 1.8+ line spacing, key term highlighting, chunked paragraphs, OpenDyslexic font recommendation |
| Low Vision | 7:1+ contrast ratio, 22px+ font, simplified layout, verbose image descriptions, reduced visual clutter |
| Cognitive/ADHD | TL;DR summary, numbered sections, max 3 sentences/block, key concept callouts, estimated reading time |
| Screen Reader | ARIA landmarks, document outline, verbose alt text, linearized reading order, table header annotations |

#### 5. Profile Agent (`agents/profile.py`)

Manages the steering file at `.kiro/steering.md`.

```python
def read_steering() -> SteeringData:
    """Read and parse the steering file into structured data."""

def update_steering(scan_result: dict, profile: str) -> SteeringData:
    """Update steering file with new scan data, increment counters, update preferences."""
```

#### 6. Bedrock Client (`bedrock_client.py`)

Shared client wrapper with retry logic.

```python
def call_bedrock(system_prompt: str, user_message: str, max_tokens: int = 4096) -> str:
    """
    Call Bedrock client.converse() with retry-once-on-failure.
    Uses model: anthropic.claude-sonnet-4-5, region: us-east-1.
    Returns the text content from the assistant response.
    Raises BedrockError with user-friendly message on double failure.
    """
```

The client is initialized once at module level:
```python
bedrock_client = boto3.client(
    service_name='bedrock-runtime',
    region_name='us-east-1'
)
```

#### 7. In-Memory Store (`store.py`)

Simple dict-based storage for session data.

```python
class DocumentStore:
    """
    In-memory store keyed by document_id (UUID string).
    Stores ingestion results, diagnosis results, and transformation results.
    Also maintains a session-level trace log for the Insights screen.
    """
    documents: dict[str, DocumentRecord]
    trace_log: list[TraceEntry]
```

### Frontend Components

#### Component Hierarchy

```mermaid
graph TD
    App[App.jsx - Router + Layout]
    App --> Sidebar[Sidebar.jsx - Fixed Nav ~200px]
    App --> MainContent[Main Content Area]
    App --> TraceSidebar[TraceSidebar.jsx - Collapsible ~280px]

    MainContent --> US[UploadScreen.jsx]
    MainContent --> DS[DiagnosisScreen.jsx]
    MainContent --> TS[TransformationScreen.jsx]
    MainContent --> IS[InsightsScreen.jsx]

    US --> FDZ[FileDropZone.jsx]
    US --> PS[ProfileSelector.jsx]
    US --> DemoBtn[Demo Button]

    DS --> IssueList[Issue List with IssueBadge.jsx]
    DS --> SG1[ScoreGauge.jsx]
    DS --> ReadStats[Readability Stats]

    TS --> ProfileSwitcher[ProfileSelector.jsx]
    TS --> SplitPanel[Split Panel View]
    SplitPanel --> OrigPanel[Original Panel + Red Badges]
    SplitPanel --> TransPanel[Transformed Panel + Green Badges]
    TS --> SG2[ScoreGauge.jsx - Before]
    TS --> SG3[ScoreGauge.jsx - After]

    IS --> WaitCard[Wait Time Eliminated Card]
    IS --> SD[SteeringDisplay.jsx]
    IS --> LH[Learning History Cards]
    IS --> AL[Agent Activity Log]
```

#### Key Component Interfaces

**ProfileSelector** — Renders four profile cards (Dyslexia, Low Vision, Cognitive/ADHD, Screen Reader). Accepts `selectedProfile` and `onSelect` callback.

**ScoreGauge** — Animated circular gauge (0-100). Accepts `score`, `label`, and optional `animateFrom` for before→after transitions. Uses CSS transitions.

**TraceSidebar** — Collapsible right panel (~280px). Accepts `traces` array. Renders entries with staggered animation (100ms delay between entries). Each entry shows agent name, action description, and elapsed time (from the `elapsed` field).

**FileDropZone** — Drag-and-drop area for PDF uploads. Handles `dragover`, `drop` events. Validates file type (PDF only). Calls `onFile(file)` callback.

**SteeringDisplay** — Renders steering file markdown content. Accepts `content` string and `changedLines` array. Highlights recently changed lines with yellow border (`#f59e0b`).

**IssueBadge** — Severity badge component. Accepts `severity` (critical/high/medium/low). Color mapping:
- `critical` → `#ef4444` (red)
- `high` → `#f59e0b` (amber/yellow)
- `medium` → `#f59e0b` (yellow/amber)
- `low` → `#6b7280` (gray)

Purple (`#7C5CFC`) and cyan (`#2ABDE8`) are brand accent colors only — used for the gradient on primary interactive elements, never for severity badges.

### API Contracts

#### POST /upload

```
Request: multipart/form-data
  - file: PDF file (optional)
  - url: string (optional)
  - text: string (optional)
  Exactly one of file, url, or text must be provided.

Response 200:
{
  "document_id": "uuid-string",
  "title": "Document Title",
  "sections": [{"heading": "...", "content": "..."}],
  "raw_text": "full extracted text",
  "source_type": "pdf" | "url" | "text",
  "page_count": 5,
  "word_count": 1200,
  "trace": [
    {
      "agent": "ingestion",
      "action": "Extracting text from PDF",
      "timestamp": "2025-01-15T10:30:00Z",
      "elapsed": "0.8s"
    }
  ]
}

Response 400: {"error": "No input provided"}
Response 422: {"error": "Failed to parse PDF: <details>"}
```

#### POST /diagnose

```
Request: application/json
{
  "document_id": "uuid-string",
  "content": "extracted text content",
  "sections": [{"heading": "...", "content": "..."}]
}

Response 200:
{
  "document_id": "uuid-string",
  "overall_score": 23,
  "total_issues": 12,
  "issues": [
    {
      "id": "issue-1",
      "type": "missing_headings",
      "severity": "critical",
      "count": 1,
      "description": "Document lacks heading structure",
      "affected_disabilities": ["screen_reader", "cognitive_adhd"],
      "location": "entire document"
    }
  ],
  "severity_summary": {"critical": 3, "high": 4, "medium": 3, "low": 2},
  "readability": {
    "reading_level": "College",
    "avg_sentence_length": 28.5,
    "avg_word_length": 5.2
  },
  "trace": [
    {
      "agent": "diagnosis",
      "action": "Analyzing accessibility barriers via Bedrock",
      "timestamp": "2025-01-15T10:30:01Z",
      "elapsed": "1.2s"
    }
  ]
}

Response 400: {"error": "Insufficient content for analysis"}
Response 502: {"error": "Bedrock service unavailable, please try again"}
```

#### POST /transform

```
Request: application/json
{
  "document_id": "uuid-string",
  "content": "extracted text content",
  "sections": [{"heading": "...", "content": "..."}],
  "profile": "dyslexia" | "low_vision" | "cognitive_adhd" | "screen_reader",
  "diagnosis": { ... diagnosis result ... }
}

Response 200:
{
  "document_id": "uuid-string",
  "profile_applied": "dyslexia",
  "transformed_sections": [{"heading": "...", "content": "..."}],
  "accessibility_score_before": 23,
  "accessibility_score_after": 87,
  "transformations_applied": [
    "Simplified sentence structure (max 15 words)",
    "Added chunked paragraphs",
    "Highlighted key terms"
  ],
  "style_recommendations": {
    "font": "OpenDyslexic",
    "font_size": "16px",
    "line_spacing": "1.8",
    "background": "#1a1a1a"
  },
  "trace": [
    {
      "agent": "transformation",
      "action": "Transforming content for dyslexia profile",
      "timestamp": "2025-01-15T10:30:05Z",
      "elapsed": "3.4s"
    }
  ]
}

Response 502: {"error": "Transformation failed, please try again"}
```

#### GET /steering

```
Response 200:
{
  "content": "# Steering File\n## Primary Disability\n...",
  "parsed": {
    "primary_disability": {"type": "dyslexia", "severity": "moderate"},
    "preferences": {...},
    "learning_history": {...},
    "session_context": {...}
  }
}
```

#### PUT /steering

```
Request: application/json
{
  "content": "updated markdown content"
}

Response 200:
{
  "success": true,
  "message": "Steering file updated"
}
```

#### POST /upload-and-process

```
Request: multipart/form-data
  - file: PDF file (optional)
  - url: string (optional)
  - text: string (optional)
  - profile: string (optional, for steering file context)

Response 200:
{
  "ingestion": { ... ingestion result ... },
  "diagnosis": { ... diagnosis result ... },
  "document_id": "uuid-string",
  "trace": [ ... combined trace entries ... ]
}
```

## Data Models

### Backend Pydantic Models

```python
from pydantic import BaseModel
from typing import Optional

# --- Trace ---
class TraceEntry(BaseModel):
    agent: str          # "ingestion" | "diagnosis" | "transformation" | "profile"
    action: str         # Human-readable description
    timestamp: str      # ISO-8601 timestamp for formal logging and ordering
    elapsed: str        # Human-friendly elapsed time, e.g. "1.2s", "0.3s"

# --- Ingestion ---
class Section(BaseModel):
    heading: str
    content: str

class IngestionResult(BaseModel):
    document_id: str
    title: str
    sections: list[Section]
    raw_text: str
    source_type: str    # "pdf" | "url" | "text" | "demo"
    page_count: int
    word_count: int
    trace: list[TraceEntry]

# --- Diagnosis ---
class Issue(BaseModel):
    id: str
    type: str
    severity: str       # "critical" | "high" | "medium" | "low"
    count: int
    description: str
    affected_disabilities: list[str]
    location: str

class ReadabilityStats(BaseModel):
    reading_level: str
    avg_sentence_length: float
    avg_word_length: float

class SeveritySummary(BaseModel):
    critical: int
    high: int
    medium: int
    low: int

class DiagnosisResult(BaseModel):
    document_id: str
    overall_score: int          # 0-100
    total_issues: int
    issues: list[Issue]
    severity_summary: SeveritySummary
    readability: ReadabilityStats
    trace: list[TraceEntry]

# --- Transformation ---
class StyleRecommendations(BaseModel):
    font: str
    font_size: str
    line_spacing: str
    background: str

class TransformationResult(BaseModel):
    document_id: str
    profile_applied: str
    transformed_sections: list[Section]
    accessibility_score_before: int
    accessibility_score_after: int
    transformations_applied: list[str]
    style_recommendations: StyleRecommendations
    trace: list[TraceEntry]

# --- Steering ---
class PrimaryDisability(BaseModel):
    type: str
    severity: str

class Preferences(BaseModel):
    font: str
    size: str
    spacing: str
    sentence_length: str
    highlights: bool

class LearningHistory(BaseModel):
    documents_scanned: int
    last_scan: Optional[str]
    avg_score_improvement: float
    preferred_transformations: list[str]
    skipped_transformations: list[str]

class SessionContext(BaseModel):
    common_doc_type: str
    subject: str
    avg_length: str
    output_format: str

class SteeringData(BaseModel):
    primary_disability: PrimaryDisability
    preferences: Preferences
    learning_history: LearningHistory
    session_context: SessionContext

# --- Store ---
class DocumentRecord(BaseModel):
    ingestion: Optional[IngestionResult] = None
    diagnosis: Optional[DiagnosisResult] = None
    transformation: Optional[TransformationResult] = None
    created_at: str
```

### Frontend TypeScript Interfaces

```typescript
// --- Trace ---
interface TraceEntry {
  agent: "ingestion" | "diagnosis" | "transformation" | "profile";
  action: string;
  timestamp: string;   // ISO-8601 for ordering
  elapsed: string;     // Human-friendly, e.g. "1.2s" — displayed in sidebar
}

// --- Ingestion ---
interface Section {
  heading: string;
  content: string;
}

interface IngestionResult {
  document_id: string;
  title: string;
  sections: Section[];
  raw_text: string;
  source_type: "pdf" | "url" | "text" | "demo";
  page_count: number;
  word_count: number;
  trace: TraceEntry[];
}

// --- Diagnosis ---
interface Issue {
  id: string;
  type: string;
  severity: "critical" | "high" | "medium" | "low";
  count: number;
  description: string;
  affected_disabilities: string[];
  location: string;
}

interface ReadabilityStats {
  reading_level: string;
  avg_sentence_length: number;
  avg_word_length: number;
}

interface SeveritySummary {
  critical: number;
  high: number;
  medium: number;
  low: number;
}

interface DiagnosisResult {
  document_id: string;
  overall_score: number;
  total_issues: number;
  issues: Issue[];
  severity_summary: SeveritySummary;
  readability: ReadabilityStats;
  trace: TraceEntry[];
}

// --- Transformation ---
interface StyleRecommendations {
  font: string;
  font_size: string;
  line_spacing: string;
  background: string;
}

interface TransformationResult {
  document_id: string;
  profile_applied: string;
  transformed_sections: Section[];
  accessibility_score_before: number;
  accessibility_score_after: number;
  transformations_applied: string[];
  style_recommendations: StyleRecommendations;
  trace: TraceEntry[];
}

// --- Steering ---
interface SteeringData {
  primary_disability: { type: string; severity: string };
  preferences: {
    font: string;
    size: string;
    spacing: string;
    sentence_length: string;
    highlights: boolean;
  };
  learning_history: {
    documents_scanned: number;
    last_scan: string | null;
    avg_score_improvement: number;
    preferred_transformations: string[];
    skipped_transformations: string[];
  };
  session_context: {
    common_doc_type: string;
    subject: string;
    avg_length: string;
    output_format: string;
  };
}

// --- Color Constants ---
const SEVERITY_COLORS = {
  critical: "#ef4444",  // red
  high: "#f59e0b",      // amber/yellow
  medium: "#f59e0b",    // yellow/amber
  low: "#6b7280",       // gray
} as const;

// Brand accent colors — gradient only, NEVER for severity badges
const BRAND = {
  purple: "#7C5CFC",
  cyan: "#2ABDE8",
} as const;
```

### Steering File Schema (`.kiro/steering.md`)

```markdown
# Claro Steering File

## Primary Disability
- Type: dyslexia
- Severity: moderate

## Preferences
- Font: OpenDyslexic
- Size: 16px
- Spacing: 1.8
- Max Sentence Length: 15 words
- Highlights: true

## Learning History
- Documents Scanned: 0
- Last Scan: never
- Avg Score Improvement: 0
- Preferred Transformations: []
- Skipped Transformations: []

## Session Context
- Common Doc Type: lecture notes
- Subject: chemistry
- Avg Length: medium
- Output Format: structured
```

### Demo Data Structure

```python
DEMO_PRIMARY = {
    "title": "CHEM 202: Molecular Orbital Theory",
    "source_type": "demo",
    "sections": [
        {
            "heading": "",  # Intentionally missing heading
            "content": "Molecular orbital theory provides a method for..."
            # Long, dense paragraphs with complex sentences,
            # no alt text references, unlabeled tables, jargon
        },
        # ... more sections with accessibility problems
    ]
}

DEMO_SECONDARY = {
    "title": "HIST 101: The Industrial Revolution",
    "source_type": "demo",
    "sections": [...]  # Different subject for steering file learning demo
}
```


## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system — essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Ingestion structural completeness

*For any* valid input (non-empty text string of 1+ characters), the Ingestion Agent's text parsing path SHALL produce output containing all required fields: `document_id` (non-empty string), `title` (string), `sections` (non-empty list), `raw_text` (non-empty string matching input content), `source_type` (one of "pdf", "url", "text", "demo"), `page_count` (integer ≥ 0), `word_count` (integer > 0 equal to the whitespace-separated token count of the input), and `trace` (non-empty list of TraceEntry).

**Validates: Requirements 1.3, 1.4**

### Property 2: Diagnosis output structural completeness

*For any* valid Bedrock response JSON parsed by the Diagnosis Agent, the output SHALL contain `overall_score` (integer 0–100), `total_issues` (integer ≥ 0), `issues` (list where each item has `id`, `type`, `severity` in {"critical","high","medium","low"}, `count`, `description`, `affected_disabilities`, and `location`), `severity_summary` (object with `critical`, `high`, `medium`, `low` integer fields), `readability` (object with `reading_level`, `avg_sentence_length`, `avg_word_length`), and `trace` (non-empty list).

**Validates: Requirements 2.2, 2.4**

### Property 3: Severity summary consistency

*For any* diagnosis result containing an `issues` array and a `severity_summary`, the sum `severity_summary.critical + severity_summary.high + severity_summary.medium + severity_summary.low` SHALL equal `total_issues`, and each severity count SHALL equal the number of issues in the `issues` array with that severity level.

**Validates: Requirements 2.5**

### Property 4: Short content rejection

*For any* text input containing fewer than 10 whitespace-separated words (including the empty string), the Diagnosis Agent SHALL return an error response indicating insufficient content, and SHALL NOT produce a scored diagnosis report.

**Validates: Requirements 2.7**

### Property 5: Transformation output structural completeness

*For any* valid Bedrock transformation response parsed by the Transformation Agent, the output SHALL contain `profile_applied` (matching the requested profile string), `transformed_sections` (non-empty list), `accessibility_score_after` (integer 0–100), `transformations_applied` (non-empty list of strings), `style_recommendations` (object with `font`, `font_size`, `line_spacing`, `background`), and `trace` (non-empty list).

**Validates: Requirements 3.5**

### Property 6: Re-transformation uses original content

*For any* document content and any two distinct disability profiles A and B, transforming with profile A and then requesting transformation with profile B SHALL produce a result based on the original extracted content — the second transformation SHALL NOT receive the output of profile A's transformation as input.

**Validates: Requirements 3.7**

### Property 7: Steering file round-trip

*For any* valid `SteeringData` object (with valid primary disability, preferences, learning history, and session context), serializing it to the steering file markdown format and then parsing it back SHALL produce a `SteeringData` object equivalent to the original.

**Validates: Requirements 4.1, 4.3**

### Property 8: Steering update increments correctly

*For any* valid `SteeringData` with `documents_scanned = N` (where N ≥ 0) and any valid scan result, after the Profile Agent applies the update, the resulting `SteeringData` SHALL have `documents_scanned = N + 1` and a `last_scan` value that is a valid ISO-8601 timestamp string.

**Validates: Requirements 4.2**

### Property 9: Trace chronological ordering

*For any* list of trace entries produced by the system during a processing pipeline (ingestion → diagnosis → transformation), the entries SHALL be sorted in non-decreasing order by their `timestamp` field.

**Validates: Requirements 5.3**

### Property 10: Bedrock retry-once semantics

*For any* Bedrock API call that fails on the first attempt, the system SHALL retry exactly once. If the retry succeeds, the result SHALL be returned normally. If the retry also fails, the system SHALL return a structured error response with a user-friendly message (not a raw exception or stack trace).

**Validates: Requirements 10.7**

## Error Handling

### Backend Error Strategy

All errors follow a consistent pattern: catch specific exceptions, log the details server-side, and return a structured JSON error response to the frontend.

#### Error Response Format

```json
{
  "error": "Human-readable error message",
  "error_code": "INGESTION_PDF_PARSE_ERROR",
  "trace": [{"agent": "ingestion", "action": "Error: ...", "timestamp": "...", "elapsed": "0.0s"}]
}
```

Errors always include a trace entry so the trace sidebar can show what went wrong.

#### Ingestion Agent Errors

| Condition | HTTP Status | Error Code | Message |
|-----------|-------------|------------|---------|
| No input provided (no file, url, or text) | 400 | `INGESTION_NO_INPUT` | "Please provide a PDF file, URL, or text to analyze" |
| PDF parse failure (pdfplumber exception) | 422 | `INGESTION_PDF_PARSE_ERROR` | "Unable to read this PDF. It may be scanned or corrupted." |
| URL unreachable / non-200 | 422 | `INGESTION_URL_ERROR` | "Could not fetch URL (HTTP {status}). Please check the link." |
| URL timeout (>10s) | 422 | `INGESTION_URL_TIMEOUT` | "The URL took too long to respond. Please try again." |
| Empty extraction result | 422 | `INGESTION_EMPTY_RESULT` | "No readable text found in this document." |

#### Diagnosis Agent Errors

| Condition | HTTP Status | Error Code | Message |
|-----------|-------------|------------|---------|
| Content too short (<10 words) | 400 | `DIAGNOSIS_INSUFFICIENT_CONTENT` | "Not enough content to analyze. Please provide a longer document." |
| Bedrock call fails (after retry) | 502 | `DIAGNOSIS_BEDROCK_ERROR` | "Our AI service is temporarily unavailable. Please try again in a moment." |
| Bedrock response unparseable | 500 | `DIAGNOSIS_PARSE_ERROR` | "We had trouble analyzing this document. Please try again." |

#### Transformation Agent Errors

| Condition | HTTP Status | Error Code | Message |
|-----------|-------------|------------|---------|
| Invalid profile name | 400 | `TRANSFORM_INVALID_PROFILE` | "Unknown profile. Please select Dyslexia, Low Vision, Cognitive/ADHD, or Screen Reader." |
| Bedrock call fails (after retry) | 502 | `TRANSFORM_BEDROCK_ERROR` | "Our AI service is temporarily unavailable. Please try again in a moment." |
| Bedrock response unparseable | 500 | `TRANSFORM_PARSE_ERROR` | "We had trouble transforming this document. Please try again." |

#### Profile Agent Errors

| Condition | HTTP Status | Error Code | Message |
|-----------|-------------|------------|---------|
| Steering file not found | 200 (auto-create) | — | Creates default steering file silently |
| Steering file parse error | 500 | `STEERING_PARSE_ERROR` | "Steering file is corrupted. Resetting to defaults." |
| Steering file write error | 500 | `STEERING_WRITE_ERROR` | "Could not save preferences. Changes may be lost." |

#### Bedrock Retry Logic

```python
def call_bedrock(system_prompt: str, user_message: str, max_tokens: int = 4096) -> str:
    """Retry once on failure. Raises BedrockError on double failure."""
    for attempt in range(2):
        try:
            response = bedrock_client.converse(
                modelId="anthropic.claude-sonnet-4-5",
                messages=[{"role": "user", "content": [{"text": user_message}]}],
                system=[{"text": system_prompt}],
                inferenceConfig={"temperature": 0.3, "maxTokens": max_tokens}
            )
            return response["output"]["message"]["content"][0]["text"]
        except ClientError as e:
            if attempt == 0:
                continue  # Retry once
            raise BedrockError(f"Bedrock unavailable after retry: {e}")
```

### Frontend Error Handling

- API errors are caught in the `useApi` hook and displayed as toast notifications with the error message from the backend.
- Network errors (fetch failures) show "Unable to connect to server. Is the backend running?"
- Loading states are shown during API calls with skeleton placeholders.
- The trace sidebar shows error trace entries in red (`#ef4444`).

## Testing Strategy

### Hackathon Context — All Testing Is Optional

This is a 13-hour hackathon project. **The 3-minute demo flow IS the test.** All automated testing (unit tests, property-based tests, integration tests) is marked as **optional/skip** in the implementation plan. Zero test code is required for the deliverable.

The correctness properties above serve as formal specifications for the design — they document what the system SHOULD guarantee. If time permits post-hackathon, they can be implemented as automated tests. For the hackathon, correctness is verified by running the demo flow end-to-end.

### Demo Flow as Validation (Primary)

The demo flow exercises the critical path through all four agents:

1. **Upload** → Ingestion Agent extracts CHEM 202 demo document
2. **Diagnose** → Diagnosis Agent returns ~23 score with 8+ issues
3. **Transform** → Transformation Agent restructures for Dyslexia profile
4. **Profile Switch** → Re-transform with Cognitive/ADHD profile (uses original content)
5. **Insights** → Steering file shows updated scan count, preferences
6. **Second Document** → HIST 101 demo shows learning (documents_scanned = 2)

This flow validates Requirements 1, 2, 3, 4, 5, 7, 8, and 12 through direct observation.

### Optional: Automated Testing (Skip for Hackathon)

If implemented post-hackathon, the testing stack would be:

- **Backend**: `pytest` for unit and integration tests
- **Property-based testing**: `hypothesis` library (minimum 100 iterations per property)
- **Frontend**: Component tests with Vitest + React Testing Library

Each correctness property (P1–P10) would map to a single Hypothesis test tagged with:
```python
# Feature: claro, Property {N}: {property_text}
```

All test tasks in the implementation plan are marked **optional**.
