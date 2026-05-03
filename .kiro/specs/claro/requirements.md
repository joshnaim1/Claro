# Requirements Document

## Introduction

Claro is a web application that makes any document instantly accessible for college students with disabilities. Students upload inaccessible documents (PDF, pasted text, or URL), select their disability profile, and receive an instantly transformed accessible version. Four specialized AI agents handle ingestion, diagnosis, transformation, and profile management — all powered by Amazon Bedrock (Claude Sonnet 4). A steering file stores the student's preferences and updates after every scan. A real-time agent trace sidebar shows each agent firing during processing.

Built for the Kiro x Cal Poly Hackathon (Track 4: Human-Centered Design), Claro addresses the gap where 95.9% of top websites fail WCAG 2.2 standards and students wait days for disability offices to manually convert documents.

## Glossary

- **Ingestion_Agent**: The agent responsible for accepting input documents (PDF, URL, or pasted text) and extracting raw text content into structured JSON. Does not call Amazon Bedrock.
- **Diagnosis_Agent**: The agent that analyzes extracted content via Amazon Bedrock and identifies accessibility barriers, returning a scored report with categorized issues.
- **Transformation_Agent**: The agent that rewrites and restructures document content via Amazon Bedrock based on a selected disability profile.
- **Profile_Agent**: The agent that manages the user's disability profile and preferences by reading and writing to the steering file.
- **Steering_File**: A markdown file located at .kiro/steering.md that stores the student's primary disability, preferences, learning history, and session context.
- **Disability_Profile**: One of four supported profiles (Dyslexia, Low_Vision, Cognitive_ADHD, Screen_Reader) that defines specific transformation rules.
- **Agent_Trace**: A timestamped log entry produced by each agent during processing, displayed in the real-time trace sidebar.
- **Accessibility_Score**: A numeric score (0-100) representing the accessibility quality of a document for a given disability profile.
- **Upload_Screen**: The main landing page (route: /) where students upload documents and select profiles.
- **Diagnosis_Screen**: The results page (route: /scan/:id) displaying identified accessibility issues and scores.
- **Transformation_Screen**: The before/after comparison page (route: /transform/:id) showing original vs. transformed content.
- **Insights_Screen**: The analytics page (route: /insights) showing steering file state, wait time savings, and agent activity logs.
- **Hook**: An automated trigger that fires agent actions based on specific events (file upload, steering file change, profile switch).
- **Structured_JSON**: The standardized JSON output format used by all agents containing content data and a trace array.

## Requirements

### Requirement 1: Document Upload and Input Acceptance

**User Story:** As a student with a disability, I want to upload documents in multiple formats, so that I can make any course material accessible regardless of how my professor shared it.

#### Acceptance Criteria

1. WHEN a PDF file is uploaded via the Upload_Screen, THE Ingestion_Agent SHALL extract text content and return Structured_JSON within 5 seconds.
2. WHEN a URL is submitted via the Upload_Screen, THE Ingestion_Agent SHALL fetch the webpage content using requests and BeautifulSoup, extract text, and return Structured_JSON.
3. WHEN plain text is pasted into the Upload_Screen text area, THE Ingestion_Agent SHALL parse the text and return Structured_JSON.
4. THE Ingestion_Agent SHALL include title, sections, raw_text, source_type, page_count, word_count, and trace array in every Structured_JSON response.
5. IF a PDF file cannot be parsed by pdfplumber, THEN THE Ingestion_Agent SHALL return an error response with a descriptive message indicating the file is unsupported.
6. IF a URL is unreachable or returns a non-200 status, THEN THE Ingestion_Agent SHALL return an error response with the HTTP status code and a descriptive message.
7. WHEN the demo button is clicked on the Upload_Screen, THE System SHALL load the pre-built CHEM 202 Molecular Orbital Theory demo document and proceed with processing.

### Requirement 2: Accessibility Diagnosis

**User Story:** As a student with a disability, I want to see a detailed diagnosis of accessibility barriers in my document, so that I understand what makes the content difficult for me to use.

#### Acceptance Criteria

1. WHEN the Ingestion_Agent completes extraction, THE Diagnosis_Agent SHALL analyze the Structured_JSON via Amazon Bedrock and return a diagnosis report.
2. THE Diagnosis_Agent SHALL return JSON containing overall_score, total_issues, issues array, severity_summary, readability statistics, and trace array.
3. THE Diagnosis_Agent SHALL identify at least 8 accessibility issues for documents with known accessibility problems.
4. WHEN an issue is identified, THE Diagnosis_Agent SHALL classify the issue with id, type, severity (critical, high, medium, low), count, description, affected_disabilities, and location.
5. THE Diagnosis_Agent SHALL categorize issues by severity and provide a severity_summary with counts for each severity level.
6. THE Diagnosis_Agent SHALL calculate readability statistics including reading level, average sentence length, and average word length.
7. IF the extracted content is empty or contains fewer than 10 words, THEN THE Diagnosis_Agent SHALL return a report indicating insufficient content for analysis.

### Requirement 3: Document Transformation by Disability Profile

**User Story:** As a student with a disability, I want my document transformed according to my specific disability profile, so that I can read and understand the content without barriers.

#### Acceptance Criteria

1. WHEN the Dyslexia profile is selected, THE Transformation_Agent SHALL restructure content with simplified sentence structure (maximum 15 words per sentence), increased line spacing (1.8 or greater), key term highlighting, OpenDyslexic font recommendation, and chunked paragraphs.
2. WHEN the Low_Vision profile is selected, THE Transformation_Agent SHALL restructure content with high contrast mode (minimum 7:1 ratio), large font sizes (22px or greater), simplified layout, verbose image descriptions, and reduced visual clutter.
3. WHEN the Cognitive_ADHD profile is selected, THE Transformation_Agent SHALL restructure content with a TL;DR summary at the top, numbered sections, chunked content (maximum 3 sentences per block), key concept callouts, and estimated reading time.
4. WHEN the Screen_Reader profile is selected, THE Transformation_Agent SHALL restructure content with proper ARIA landmark descriptions, document structure outline, verbose alt text, linearized reading order, and table header annotations.
5. THE Transformation_Agent SHALL return JSON containing profile_applied, transformed_sections, accessibility_score_after, transformations_applied, style_recommendations, and trace array.
6. THE Transformation_Agent SHALL complete transformation and return results within 15 seconds.
7. WHEN a different Disability_Profile is selected after an initial transformation, THE Transformation_Agent SHALL re-transform the original content using the newly selected profile rules.

### Requirement 4: Profile Management and Steering File

**User Story:** As a student with a disability, I want the system to remember my preferences and learn from my usage over time, so that each subsequent document is transformed more accurately for my needs.

#### Acceptance Criteria

1. THE Profile_Agent SHALL read the Steering_File to load the student's primary disability, preferences, and learning history on application start.
2. WHEN a scan completes, THE Profile_Agent SHALL update the Steering_File with incremented scan count, current timestamp, and any new preferences.
3. THE Steering_File SHALL contain sections for Primary Disability, Preferences, Learning History, and Session Context.
4. WHEN a second document is uploaded, THE Profile_Agent SHALL demonstrate learning by reflecting incremented documents_scanned count and accumulated learned preferences in the Steering_File.
5. THE Profile_Agent SHALL expose the current Steering_File contents via the GET /steering endpoint.
6. WHEN the PUT /steering endpoint is called with updated content, THE Profile_Agent SHALL write the changes to the Steering_File.

### Requirement 5: Real-Time Agent Trace Sidebar

**User Story:** As a student (and hackathon demo viewer), I want to see a real-time trace of each agent firing during processing, so that I understand what the system is doing and can trust the transformation process.

#### Acceptance Criteria

1. THE System SHALL display an agent trace sidebar on the Diagnosis_Screen and Transformation_Screen showing timestamped entries for each agent action.
2. WHEN an agent produces a trace entry, THE System SHALL render the entry in the sidebar with a staggered animation effect.
3. THE System SHALL display trace entries chronologically with the agent name, action description, and timestamp for each entry.
4. THE Insights_Screen SHALL display a full agent activity log containing all trace entries from all agents in chronological order.

### Requirement 6: Hook-Based Automation

**User Story:** As a student with a disability, I want the system to automatically diagnose documents when I upload them and re-transform when I switch profiles, so that I get results without extra manual steps.

#### Acceptance Criteria

1. WHEN a file is uploaded via the Upload_Screen, THE Auto_Diagnose hook SHALL automatically trigger the Ingestion_Agent followed by the Diagnosis_Agent without requiring additional user action.
2. WHEN the Steering_File is modified, THE Steering_File_Sync hook SHALL log the changes to the agent activity log.
3. WHEN the student switches their Disability_Profile on the Transformation_Screen, THE Profile_Change_Watcher hook SHALL automatically re-run the Transformation_Agent with the new profile.

### Requirement 7: Before/After Transformation View

**User Story:** As a student with a disability, I want to see a side-by-side comparison of the original and transformed document, so that I can understand how the content was improved for my needs.

#### Acceptance Criteria

1. THE Transformation_Screen SHALL display a split-panel view with the original content on the left and the transformed content on the right.
2. THE Transformation_Screen SHALL display red issue badges on the original content panel indicating identified accessibility barriers.
3. THE Transformation_Screen SHALL display green resolved badges on the transformed content panel indicating fixed accessibility issues.
4. THE Transformation_Screen SHALL display an Accessibility_Score gauge that animates from the before score to the after score.
5. THE Transformation_Screen SHALL include a profile switcher allowing the student to select any of the four supported Disability_Profiles.
6. WHEN the student selects a different profile via the profile switcher, THE Transformation_Screen SHALL update the transformed content panel and score gauge to reflect the new profile transformation.

### Requirement 8: Insights and Learning Dashboard

**User Story:** As a student with a disability, I want to see how much time the system has saved me and how it has learned my preferences, so that I feel confident the tool is improving my experience over time.

#### Acceptance Criteria

1. THE Insights_Screen SHALL display a Wait Time Eliminated card showing the actual processing time compared to the typical 3-5 business day wait for manual disability office conversion.
2. THE Insights_Screen SHALL display the current Steering_File contents in a readable format.
3. THE Insights_Screen SHALL display the learning history showing how preferences have evolved across scans.
4. THE Insights_Screen SHALL display a full agent activity log with all trace entries from the current session in chronological order.
5. THE Insights_Screen SHALL visually highlight recently changed lines in the Steering_File display with a distinct border or background color to indicate updates from the most recent scan.

### Requirement 9: Upload Screen and Navigation

**User Story:** As a student with a disability, I want a clear and simple upload interface, so that I can quickly submit my documents without confusion.

#### Acceptance Criteria

1. THE Upload_Screen SHALL provide a drag-and-drop zone for PDF file uploads.
2. THE Upload_Screen SHALL provide a text area for pasting document content directly.
3. THE Upload_Screen SHALL provide a URL input field for submitting webpage links.
4. THE Upload_Screen SHALL provide a demo button that loads the pre-built demo document for immediate processing.
5. THE Upload_Screen SHALL provide a Disability_Profile selector allowing the student to choose from Dyslexia, Low_Vision, Cognitive_ADHD, or Screen_Reader before processing.
6. THE System SHALL use a fixed sidebar navigation layout for navigating between Upload_Screen, Diagnosis_Screen, Transformation_Screen, and Insights_Screen.

### Requirement 10: API Endpoint Structure

**User Story:** As a developer, I want well-defined API endpoints, so that the frontend can communicate with the backend agents reliably.

#### Acceptance Criteria

1. WHEN a POST request is sent to /upload with a PDF file, THE System SHALL run the Ingestion_Agent and return Structured_JSON.
2. WHEN a POST request is sent to /diagnose with extracted content, THE System SHALL run the Diagnosis_Agent via Amazon Bedrock and return the diagnosis report.
3. WHEN a POST request is sent to /transform with extracted content and a Disability_Profile, THE System SHALL run the Transformation_Agent via Amazon Bedrock and return the transformed content.
4. WHEN a GET request is sent to /steering, THE System SHALL return the current Steering_File contents.
5. WHEN a PUT request is sent to /steering with updated content, THE System SHALL update the Steering_File and return confirmation.
6. WHEN a POST request is sent to /upload-and-process with a document, THE System SHALL chain the Ingestion_Agent followed by the Diagnosis_Agent and return both results.
7. IF an Amazon Bedrock API call fails or times out, THE System SHALL retry once and display a user-friendly error message if the retry also fails.

### Requirement 11: Design System and Visual Presentation

**User Story:** As a student with a disability, I want a clean dark-themed interface with clear visual hierarchy, so that the tool itself does not create additional accessibility barriers for me.

#### Acceptance Criteria

1. THE System SHALL use a dark theme with background colors ranging from #1a1a1a to #0f172a.
2. THE System SHALL use a purple (#7C5CFC) to cyan (#2ABDE8) accent gradient for primary interactive elements.
3. THE System SHALL use #ef4444 for error and critical severity indicators, #22c55e for success and resolved indicators, and #f59e0b for warning and major severity indicators.
4. THE System SHALL use system sans-serif for body text and monospace for code and technical content.
5. THE System SHALL use a fixed sidebar layout for primary navigation.

### Requirement 12: Demo Flow Support

**User Story:** As a hackathon presenter, I want a smooth 3-minute demo flow with pre-built data, so that I can demonstrate all features reliably within the time constraint.

#### Acceptance Criteria

1. THE System SHALL include a pre-built demo document simulating a CHEM 202 Molecular Orbital Theory lecture with intentional accessibility problems (long sentences, missing headings, dense paragraphs, no alt text references, complex tables).
2. THE System SHALL include a secondary demo document on a different subject for demonstrating Steering_File learning across multiple scans.
3. WHEN the primary demo document is processed, THE Diagnosis_Agent SHALL return an Accessibility_Score of approximately 23 out of 100.
4. WHEN the primary demo document is transformed with the Dyslexia profile, THE Transformation_Agent SHALL produce visibly restructured content with simplified sentences and chunked paragraphs.
5. WHEN the secondary demo document is processed after the primary document, THE Steering_File SHALL show incremented documents_scanned count and accumulated learned preferences.
