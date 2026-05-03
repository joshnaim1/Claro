# Implementation Plan: Claro

## Overview

Claro is a document accessibility platform for college students with disabilities. This plan follows the strict build priority: backend agents first, then frontend screens, then trace sidebar animation, then steering file visibility, and finally demo data, hooks, and polish. Each task targets 30–60 minutes of implementation time. All test tasks are optional — the 3-minute demo flow is the test.

## Tasks

- [x] 1. Backend foundation — Pydantic models, shared client, and in-memory store
  - [x] 1.1 Create `backend/models.py` with all Pydantic models
    - Define TraceEntry, Section, IngestionResult, Issue, ReadabilityStats, SeveritySummary, DiagnosisResult, StyleRecommendations, TransformationResult, PrimaryDisability, Preferences, LearningHistory, SessionContext, SteeringData, DocumentRecord
    - Include all field types and defaults as specified in the design
    - _Requirements: 1.4, 2.2, 3.5, 4.1_

  - [x] 1.2 Create `backend/bedrock_client.py` with retry-once Bedrock wrapper
    - Initialize `boto3.client('bedrock-runtime', region_name='us-east-1')` at module level
    - Implement `call_bedrock(system_prompt, user_message, max_tokens=4096)` using `client.converse()` with `anthropic.claude-sonnet-4-5`
    - Implement retry-once logic: catch `ClientError`, retry once, raise `BedrockError` on double failure
    - Use `temperature=0.3` in inferenceConfig
    - _Requirements: 10.7_

  - [x] 1.3 Create `backend/store.py` with in-memory document store
    - Implement `DocumentStore` class with `documents: dict[str, DocumentRecord]` and `trace_log: list[TraceEntry]`
    - Add methods: `save_ingestion(doc_id, result)`, `save_diagnosis(doc_id, result)`, `save_transformation(doc_id, result)`, `get_document(doc_id)`, `add_trace(entry)`
    - Instantiate a module-level singleton `store = DocumentStore()`
    - _Requirements: 10.1, 10.2, 10.3_

  - [x] 1.4 Create `backend/requirements.txt` with all Python dependencies
    - Include: fastapi, uvicorn, pydantic, boto3, pdfplumber, requests, beautifulsoup4, python-multipart
    - _Requirements: 10.1_

- [x] 2. Backend agents — All four agents returning correct JSON
  - [x] 2.1 Create `backend/agents/__init__.py` (empty init)
    - _Requirements: 10.1_

  - [x] 2.2 Implement Ingestion Agent (`backend/agents/ingestion.py`)
    - Implement `ingest(file, url, text)` function accepting optional UploadFile, URL string, or raw text
    - PDF path: use `pdfplumber.open()` on uploaded file bytes, iterate pages, extract text
    - URL path: use `requests.get()` with 10s timeout, parse with `BeautifulSoup(html, 'html.parser')`, extract `<p>`, `<h1>`–`<h6>`, `<li>`, `<table>` elements
    - Text path: split on double newlines for sections, use first line as title
    - Return `IngestionResult` with document_id (uuid4), title, sections, raw_text, source_type, page_count, word_count, and trace array
    - Handle errors: no input → 400, PDF parse failure → 422, URL unreachable → 422, empty result → 422
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5, 1.6_

  - [x] 2.3 Implement Diagnosis Agent (`backend/agents/diagnosis.py`)
    - Implement `diagnose(content: IngestionResult)` function
    - Reject content with fewer than 10 words (return 400 error)
    - Build system prompt instructing Claude to act as accessibility auditor: identify barriers across all four profiles, score by severity, calculate overall score 0–100, compute readability stats, return structured JSON
    - **Prompt engineering note:** End the system prompt with "Respond with ONLY valid JSON matching this exact schema. No markdown, no preamble, no explanation." and include an example of the expected output shape in the prompt. This prevents malformed responses and saves significant debugging time.
    - Call `call_bedrock()` with system prompt and document content as user message
    - Parse Bedrock JSON response into `DiagnosisResult`
    - Handle errors: insufficient content → 400, Bedrock failure → 502, unparseable response → 500
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 2.7_

  - [x] 2.4 Implement Transformation Agent (`backend/agents/transformation.py`)
    - Implement `transform(content: IngestionResult, profile: str, diagnosis: DiagnosisResult)` function
    - Define four profile-specific system prompts (Dyslexia, Low Vision, Cognitive/ADHD, Screen Reader) with transformation rules from the design
    - **Prompt engineering note:** Each profile system prompt must end with "Respond with ONLY valid JSON matching this exact schema. No markdown, no preamble, no explanation." and include an example of the expected output shape. This is critical — four different prompts means four chances for malformed JSON. Spend extra time here.
    - Validate profile name, return 400 for invalid profiles
    - Call `call_bedrock()` with profile system prompt and original content as user message
    - Parse Bedrock JSON response into `TransformationResult` with transformed_sections, score_after, transformations_applied, style_recommendations
    - Handle errors: invalid profile → 400, Bedrock failure → 502, unparseable response → 500
    - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 3.7_

  - [x] 2.5 Implement Profile Agent (`backend/agents/profile.py`)
    - Implement `read_steering()` → `SteeringData`: read `.kiro/steering.md`, parse markdown sections into SteeringData fields; auto-create default file if missing
    - Implement `update_steering(scan_result, profile)` → `SteeringData`: increment documents_scanned, update last_scan timestamp, update preferences from profile, write back to file
    - Implement `write_steering(content: str)`: write raw markdown content to steering file
    - Handle errors: file not found → auto-create, parse error → reset to defaults, write error → 500
    - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5, 4.6_

  - [ ]* 2.6 Write property tests for Ingestion Agent
    - **Property 1: Ingestion structural completeness**
    - **Validates: Requirements 1.3, 1.4**

  - [ ]* 2.7 Write property tests for Diagnosis Agent
    - **Property 2: Diagnosis output structural completeness**
    - **Property 3: Severity summary consistency**
    - **Property 4: Short content rejection**
    - **Validates: Requirements 2.2, 2.4, 2.5, 2.7**

  - [ ]* 2.8 Write property tests for Transformation Agent
    - **Property 5: Transformation output structural completeness**
    - **Property 6: Re-transformation uses original content**
    - **Validates: Requirements 3.5, 3.7**

  - [ ]* 2.9 Write property tests for Profile Agent
    - **Property 7: Steering file round-trip**
    - **Property 8: Steering update increments correctly**
    - **Validates: Requirements 4.1, 4.2, 4.3**

  - [ ]* 2.10 Write property test for Bedrock client retry logic
    - **Property 10: Bedrock retry-once semantics**
    - **Validates: Requirements 10.7**

- [x] 3. Backend API routes — FastAPI app wiring all agents together
  - [x] 3.1 Create `backend/main.py` with FastAPI app and all route handlers
    - Configure CORS to allow all localhost origins (ports 3000, 5173)
    - Implement `POST /upload` → call Ingestion Agent, save to store, return IngestionResult
    - Implement `POST /diagnose` → call Diagnosis Agent, save to store, return DiagnosisResult
    - Implement `POST /transform` → call Transformation Agent (using original content from store, not previous transformation), save to store, return TransformationResult
    - Implement `GET /steering` → call Profile Agent read_steering, return content + parsed data
    - Implement `PUT /steering` → call Profile Agent write_steering, return confirmation
    - Implement `POST /upload-and-process` → chain Ingestion → Diagnosis → Profile Agent update, return combined result
    - All error responses include trace entries for the trace sidebar
    - _Requirements: 10.1, 10.2, 10.3, 10.4, 10.5, 10.6, 10.7, 3.7_

  - [ ]* 3.2 Write integration tests for API endpoints
    - Test each endpoint with valid and invalid inputs
    - Test the upload-and-process chain
    - **Validates: Requirements 10.1–10.7**

- [x] 4. Checkpoint — Backend agents working
  - Ensure all four agents return correct JSON. Test with a manual curl or HTTP client call to each endpoint. Verify Bedrock calls succeed with retry. Ask the user if questions arise.

- [x] 5. Frontend foundation — React app shell, routing, and shared components
  - [x] 5.1 Initialize React app with Vite, install dependencies
    - Set up React 18 + Vite project in `frontend/`
    - Install dependencies: react-router-dom, tailwindcss, postcss, autoprefixer
    - Configure Tailwind with dark theme defaults (background #0f172a / #1a1a1a)
    - Create `frontend/src/utils/constants.js` with SEVERITY_COLORS, BRAND colors, API_BASE_URL, profile configs
    - _Requirements: 11.1, 11.2, 11.3, 11.4_

  - [x] 5.2 Create `frontend/src/App.jsx` with router and layout shell
    - Set up React Router with routes: `/` (Upload), `/scan/:id` (Diagnosis), `/transform/:id` (Transformation), `/insights` (Insights)
    - Create layout with fixed Sidebar on left (~200px), main content area in center, and TraceSidebar slot on right
    - _Requirements: 9.6, 11.5_

  - [x] 5.3 Create `frontend/src/components/Sidebar.jsx` — fixed navigation sidebar
    - Render nav links to all four screens with icons
    - Highlight active route
    - Dark theme styling with brand accent on active item
    - _Requirements: 9.6, 11.5_

  - [x] 5.4 Create `frontend/src/hooks/useApi.js` — fetch wrapper hook
    - Implement `useApi()` hook returning `{ loading, error, request }` where `request(url, options)` handles fetch, JSON parsing, and error extraction
    - Show "Unable to connect to server. Is the backend running?" on network errors
    - _Requirements: 10.1_

- [x] 6. Frontend screens — Upload, Diagnosis, Transformation, Insights
  - [x] 6.1 Create `frontend/src/components/ProfileSelector.jsx`
    - Render four profile cards: Dyslexia, Low Vision, Cognitive/ADHD, Screen Reader
    - Accept `selectedProfile` and `onSelect` callback props
    - Highlight selected card with brand gradient border
    - _Requirements: 9.5, 7.5_

  - [x] 6.2 Create `frontend/src/components/FileDropZone.jsx`
    - Implement drag-and-drop zone for PDF uploads
    - Handle dragover, drop events; validate PDF file type
    - Call `onFile(file)` callback on valid drop
    - Also support click-to-browse file selection
    - _Requirements: 9.1_

  - [x] 6.3 Create `frontend/src/pages/UploadScreen.jsx`
    - Compose FileDropZone, text area for pasting, URL input field, ProfileSelector, and Demo button
    - On submit: call `POST /upload-and-process` with file/url/text + selected profile
    - On demo button click: call `POST /upload-and-process` with demo flag
    - Navigate to `/scan/:id` on success with ingestion + diagnosis data
    - _Requirements: 9.1, 9.2, 9.3, 9.4, 9.5, 1.7, 12.1_

  - [x] 6.4 Create `frontend/src/components/ScoreGauge.jsx` — animated circular score gauge
    - Accept `score` (0–100), `label`, and optional `animateFrom` props
    - Render circular SVG gauge with CSS transition animation
    - Color: red for 0–33, amber for 34–66, green for 67–100
    - _Requirements: 7.4_

  - [x] 6.5 Create `frontend/src/components/IssueBadge.jsx` — severity badge
    - Accept `severity` prop (critical/high/medium/low)
    - Map to colors: critical → #ef4444, high → #f59e0b, medium → #f59e0b, low → #6b7280
    - _Requirements: 11.3, 2.4_

  - [x] 6.6 Create `frontend/src/pages/DiagnosisScreen.jsx`
    - Display overall accessibility score via ScoreGauge
    - Render issues list with IssueBadge for each issue (severity, description, affected disabilities)
    - Display severity summary counts
    - Display readability statistics (reading level, avg sentence length, avg word length)
    - Include "Transform" button navigating to `/transform/:id`
    - Receive data from route state or fetch from store
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 5.1_

  - [x] 6.7 Create `frontend/src/pages/TransformationScreen.jsx`
    - Split-panel view: original content (left) with red issue badges, transformed content (right) with green resolved badges
    - Display before/after ScoreGauge with animation from before→after score
    - Include ProfileSelector for switching profiles
    - On profile switch: call `POST /transform` with new profile and original content, update transformed panel and scores
    - Display list of transformations_applied and style_recommendations
    - _Requirements: 7.1, 7.2, 7.3, 7.4, 7.5, 7.6, 3.7_

  - [x] 6.8 Create `frontend/src/components/SteeringDisplay.jsx`
    - Render steering file markdown content as formatted display
    - Accept `content` string and `changedLines` array
    - Highlight recently changed lines with yellow border (#f59e0b)
    - _Requirements: 8.2, 8.5_

  - [x] 6.9 Create `frontend/src/pages/InsightsScreen.jsx`
    - Display Wait Time Eliminated card (processing time vs. 3–5 business day manual conversion)
    - Display current steering file contents via SteeringDisplay component
    - Display learning history cards showing preference evolution across scans
    - Display full agent activity log with all trace entries in chronological order
    - Fetch steering data from `GET /steering`
    - _Requirements: 8.1, 8.2, 8.3, 8.4, 8.5, 5.4_

  - [ ]* 6.10 Write unit tests for frontend components
    - Test ProfileSelector selection callback
    - Test ScoreGauge renders correct score
    - Test IssueBadge color mapping
    - **Validates: Requirements 7.4, 7.5, 11.3**

- [x] 7. Checkpoint — Frontend screens rendering
  - Ensure Upload, Diagnosis, Transformation, and Insights screens display data correctly. Verify navigation between screens works. Ask the user if questions arise.

- [x] 8. Trace sidebar — Collapsible agent trace panel with staggered animation
  - [x] 8.1 Create `frontend/src/hooks/useTrace.js` — trace animation state hook
    - Accept `traces` array, return `visibleTraces` with staggered reveal
    - Use `setTimeout` with 100ms delay between entries to simulate real-time feel
    - Reset visible traces when new trace array is received
    - _Requirements: 5.2_

  - [x] 8.2 Create `frontend/src/components/TraceSidebar.jsx` — collapsible right panel
    - Render as ~280px collapsible panel on the right side
    - Display each trace entry with agent name (color-coded), action description, and elapsed time
    - Use `useTrace` hook for staggered entry animation
    - Show error trace entries in red (#ef4444)
    - Include collapse/expand toggle button
    - _Requirements: 5.1, 5.2, 5.3_

  - [x] 8.3 Wire TraceSidebar into DiagnosisScreen and TransformationScreen
    - Pass trace arrays from API responses to TraceSidebar
    - Ensure traces display during and after processing on both screens
    - _Requirements: 5.1, 5.2, 5.3_

  - [ ]* 8.4 Write unit tests for useTrace hook
    - Test staggered reveal timing
    - Test reset on new trace array
    - **Property 9: Trace chronological ordering**
    - **Validates: Requirements 5.2, 5.3**

- [x] 9. Checkpoint — Trace sidebar animating
  - Ensure trace sidebar shows staggered entries on Diagnosis and Transformation screens. Verify collapse/expand works. Ask the user if questions arise.

- [x] 10. Steering file visibility — Insights screen shows changes with highlighted diffs
  - [x] 10.1 Create initial `.kiro/steering.md` with default values
    - Write the default steering file with sections: Primary Disability (dyslexia/moderate), Preferences (OpenDyslexic, 16px, 1.8 spacing, 15 words max, highlights true), Learning History (0 scans, never, 0 improvement, empty lists), Session Context (lecture notes, chemistry, medium, structured)
    - _Requirements: 4.1, 4.3_

  - [x] 10.2 Enhance InsightsScreen to track and highlight steering file changes
    - After a scan completes, compare previous steering content with current content
    - Pass `changedLines` array to SteeringDisplay to highlight updated fields with yellow border
    - Show diff between pre-scan and post-scan steering file state
    - _Requirements: 8.5_

  - [ ]* 10.3 Write integration tests for steering file round-trip
    - Test read → update → read cycle
    - **Validates: Requirements 4.1, 4.2, 4.3**

- [x] 11. Checkpoint — Steering file updating visibly
  - Ensure Insights screen shows steering file content with highlighted changes after a scan. Ask the user if questions arise.

- [x] 12. Demo data — Pre-built CHEM 202 and HIST 101 documents
  - [x] 12.1 Create `backend/demo_data.py` with CHEM 202 primary demo document
    - Build `DEMO_PRIMARY` dict with title "CHEM 202: Molecular Orbital Theory"
    - Include intentional accessibility problems: long dense sentences (28+ words avg), missing headings (empty heading fields), no alt text references, complex unlabeled tables, jargon-heavy paragraphs, no document structure
    - Set source_type to "demo"
    - Content should produce a diagnosis score of approximately 23/100
    - _Requirements: 12.1, 12.3_

  - [x] 12.2 Add HIST 101 secondary demo document to `backend/demo_data.py`
    - Build `DEMO_SECONDARY` dict with title "HIST 101: The Industrial Revolution"
    - Different subject matter to demonstrate steering file learning across scans
    - Include similar accessibility problems but in a humanities context
    - _Requirements: 12.2, 12.5_

  - [x] 12.3 Wire demo data into API — add demo endpoint/flag support
    - In `POST /upload-and-process`, detect demo request (e.g., `demo=true` form field or `POST /demo` endpoint)
    - Load `DEMO_PRIMARY` as the ingestion result, skip actual file parsing
    - Chain into Diagnosis Agent as normal
    - Support loading `DEMO_SECONDARY` via a second demo button or parameter
    - _Requirements: 1.7, 12.1, 12.2_

- [x] 13. Kiro hooks — Verify auto-diagnose and profile watcher, build steering file sync
    - **Note:** Tasks 13.1 and 13.3 are verification-only — the behavior is already implemented in earlier tasks (3.1 wires `POST /upload-and-process` for auto-diagnose, 6.7 wires profile switch → `POST /transform`). Only 13.2 (steering file sync logging) is genuinely new work. This task should take ~15 minutes total.
  - [x] 13.1 Verify Auto-Diagnose hook behavior
    - Confirm the Upload_Screen uses `POST /upload-and-process` to chain Ingestion → Diagnosis automatically without a separate "scan" button (already built in Tasks 3.1 and 6.3)
    - If not wired correctly, fix the UploadScreen to use the chained endpoint
    - _Requirements: 6.1_

  - [x] 13.2 Create Steering File Sync hook (new work)
    - Hook triggers when `.kiro/steering.md` is modified
    - Logs the changes to the agent activity log on the Insights screen
    - Implement as a frontend polling mechanism or backend file-watch that adds trace entries when steering file changes
    - _Requirements: 6.2_

  - [x] 13.3 Verify Profile Change Watcher hook behavior
    - Confirm the TransformationScreen's profile switcher calls `POST /transform` with the new profile on selection change (already built in Task 6.7)
    - If not wired correctly, fix the onSelect handler to trigger re-transformation
    - _Requirements: 6.3_

  - [ ]* 13.4 Write integration tests for hook behaviors
    - Test auto-diagnose chain fires on upload
    - Test steering sync logs changes
    - Test profile switch triggers re-transformation
    - **Validates: Requirements 6.1, 6.2, 6.3**

- [x] 14. Polish and demo flow validation
  - [x] 14.1 End-to-end demo flow walkthrough
    - Verify the full demo flow: Upload CHEM 202 → Diagnosis (~23 score, 8+ issues) → Transform (Dyslexia) → Switch profile (Cognitive/ADHD) → Insights (steering updated) → Upload HIST 101 → Insights (documents_scanned = 2, learned preferences)
    - Fix any broken navigation, missing data passing, or visual issues discovered during walkthrough
    - _Requirements: 12.1, 12.2, 12.3, 12.4, 12.5_

  - [x] 14.2 Visual polish — dark theme consistency and responsive layout
    - Ensure consistent dark theme (#0f172a / #1a1a1a backgrounds) across all screens
    - Verify brand gradient (purple #7C5CFC → cyan #2ABDE8) on primary interactive elements
    - Verify severity colors are correct (red for critical, amber for high/medium, gray for low)
    - Ensure layout works at common screen sizes (1280px+)
    - _Requirements: 11.1, 11.2, 11.3, 11.4, 11.5_

- [x] 15. Final checkpoint — Full demo ready
  - Ensure all tests pass, the complete demo flow works end-to-end, and the application is ready for the 3-minute hackathon presentation. Ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional and should be skipped for the hackathon — the demo flow IS the test.
- Each task references specific requirements for traceability.
- Checkpoints are placed at each build priority boundary for incremental validation.
- The `POST /transform` endpoint must always use original extracted content (from store), never a previous transformation's output, to satisfy Requirement 3.7.
- Property-based tests (Properties 1–10) are documented in optional tasks for post-hackathon implementation.
