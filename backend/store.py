"""In-memory document store for the Claro platform.

Provides session-level storage for document records (ingestion, diagnosis,
transformation results) and a global trace log for the Insights screen.
"""

from datetime import datetime, timezone

from models import (
    DocumentRecord,
    IngestionResult,
    DiagnosisResult,
    TransformationResult,
    TraceEntry,
)


class DocumentStore:
    """In-memory store keyed by document_id (UUID string).

    Stores ingestion results, diagnosis results, and transformation results.
    Also maintains a session-level trace log for the Insights screen.
    """

    def __init__(self) -> None:
        self.documents: dict[str, DocumentRecord] = {}
        self.trace_log: list[TraceEntry] = []

    def save_ingestion(self, doc_id: str, result: IngestionResult) -> None:
        """Save an ingestion result, creating a new DocumentRecord if needed."""
        if doc_id in self.documents:
            self.documents[doc_id].ingestion = result
        else:
            self.documents[doc_id] = DocumentRecord(
                ingestion=result,
                created_at=datetime.now(timezone.utc).isoformat(),
            )

    def save_diagnosis(self, doc_id: str, result: DiagnosisResult) -> None:
        """Save a diagnosis result to an existing document record."""
        if doc_id in self.documents:
            self.documents[doc_id].diagnosis = result

    def save_transformation(self, doc_id: str, result: TransformationResult) -> None:
        """Save a transformation result to an existing document record."""
        if doc_id in self.documents:
            self.documents[doc_id].transformation = result

    def get_document(self, doc_id: str) -> DocumentRecord | None:
        """Return the document record for the given id, or None if not found."""
        return self.documents.get(doc_id)

    def add_trace(self, entry: TraceEntry) -> None:
        """Append a single trace entry to the global trace log."""
        self.trace_log.append(entry)

    def add_traces(self, entries: list[TraceEntry]) -> None:
        """Append multiple trace entries to the global trace log."""
        self.trace_log.extend(entries)


# Module-level singleton used across the application
store = DocumentStore()
