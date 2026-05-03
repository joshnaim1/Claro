"""Pydantic models for the Claro document accessibility platform.

Defines all request/response models used across the four agents
(Ingestion, Diagnosis, Transformation, Profile) and the in-memory store.
"""

from pydantic import BaseModel
from typing import Optional


# --- Trace ---

class TraceEntry(BaseModel):
    """A single trace log entry produced by an agent during processing."""
    agent: str          # "ingestion" | "diagnosis" | "transformation" | "profile"
    action: str         # Human-readable description
    timestamp: str      # ISO-8601 timestamp for formal logging and ordering
    elapsed: str        # Human-friendly elapsed time, e.g. "1.2s", "0.3s"


# --- Ingestion ---

class Section(BaseModel):
    """A document section with an optional heading and content body."""
    heading: str
    content: str


class IngestionResult(BaseModel):
    """Output from the Ingestion Agent after extracting document content."""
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
    """A single accessibility issue identified by the Diagnosis Agent."""
    id: str
    type: str
    severity: str       # "critical" | "high" | "medium" | "low"
    count: int
    description: str
    affected_disabilities: list[str]
    location: str


class ReadabilityStats(BaseModel):
    """Readability metrics computed during diagnosis."""
    reading_level: str
    avg_sentence_length: float
    avg_word_length: float


class SeveritySummary(BaseModel):
    """Counts of issues grouped by severity level."""
    critical: int
    high: int
    medium: int
    low: int


class DiagnosisResult(BaseModel):
    """Output from the Diagnosis Agent after analyzing accessibility barriers."""
    document_id: str
    overall_score: int          # 0-100
    total_issues: int
    issues: list[Issue]
    severity_summary: SeveritySummary
    readability: ReadabilityStats
    trace: list[TraceEntry]


# --- Transformation ---

class StyleRecommendations(BaseModel):
    """Profile-specific style recommendations for rendering transformed content."""
    font: str
    font_size: str
    line_spacing: str
    background: str


class TransformationResult(BaseModel):
    """Output from the Transformation Agent after rewriting content for a profile."""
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
    """The student's primary disability type and severity."""
    type: str
    severity: str


class Preferences(BaseModel):
    """The student's display and content preferences."""
    font: str
    size: str
    spacing: str
    sentence_length: str
    highlights: bool


class LearningHistory(BaseModel):
    """Accumulated learning data from past document scans."""
    documents_scanned: int
    last_scan: Optional[str] = None
    avg_score_improvement: float
    preferred_transformations: list[str]
    skipped_transformations: list[str]


class SessionContext(BaseModel):
    """Context about the student's typical document usage patterns."""
    common_doc_type: str
    subject: str
    avg_length: str
    output_format: str


class AccumulatedIntelligence(BaseModel):
    """Cross-document intelligence accumulated over all scans."""
    total_documents: int = 0
    subject_distribution: dict = {}
    avg_document_readability: float = 0
    avg_score_before: float = 0
    avg_score_after: float = 0
    most_effective_profile: str = "none"
    most_common_issues: list[str] = []
    estimated_user_level: str = "unknown"
    transformation_success_rate: float = 0
    profile_scores: dict = {}  # {profile: [list of improvements]}


class SteeringData(BaseModel):
    """Parsed contents of the .kiro/steering.md file."""
    primary_disability: PrimaryDisability
    preferences: Preferences
    learning_history: LearningHistory
    session_context: SessionContext
    accumulated_intelligence: AccumulatedIntelligence = AccumulatedIntelligence()


# --- Store ---

class DocumentRecord(BaseModel):
    """A stored document with optional results from each processing stage."""
    ingestion: Optional[IngestionResult] = None
    diagnosis: Optional[DiagnosisResult] = None
    transformation: Optional[TransformationResult] = None
    created_at: str
