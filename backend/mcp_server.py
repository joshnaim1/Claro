#!/usr/bin/env python3
"""Claro MCP Server — Document Accessibility as a Tool.

Exposes Claro's accessibility diagnosis and transformation agents as MCP tools
that can be called by Kiro, Claude, or any MCP-compatible AI tool.

Imports and reuses the same core logic as the FastAPI backend — no duplication.
"""

import sys
from pathlib import Path

# Ensure the backend directory is on sys.path so agent modules can be imported
sys.path.insert(0, str(Path(__file__).resolve().parent))

from mcp.server.fastmcp import FastMCP

# Import existing agent logic — same functions the FastAPI routes call
from agents.ingestion import ingest
from agents.diagnosis import diagnose
from agents.transformation import transform
from agents.profile import update_steering, read_steering
from models import IngestionResult, Section, TraceEntry

import asyncio
import uuid
import time
from datetime import datetime, timezone


# ---------------------------------------------------------------------------
# MCP Server setup
# ---------------------------------------------------------------------------

mcp = FastMCP(
    "claro-accessibility",
    instructions=(
        "Transform documents for accessibility. Diagnose barriers, transform "
        "content for Dyslexia, Low Vision, Cognitive/ADHD, and Screen Reader profiles."
    ),
)


# ---------------------------------------------------------------------------
# Helper: create an IngestionResult from plain text
# ---------------------------------------------------------------------------

def _text_to_ingestion(text: str, title: str) -> IngestionResult:
    """Convert plain text into an IngestionResult without calling the async ingest function."""
    import re

    text = text.strip()
    blocks = re.split(r"\n\s*\n", text)
    blocks = [b.strip() for b in blocks if b.strip()]

    sections = []
    for i, block in enumerate(blocks):
        lines = block.split("\n")
        if len(lines) > 1 and len(lines[0]) < 80:
            sections.append(Section(heading=lines[0].strip(), content="\n".join(lines[1:]).strip()))
        else:
            sections.append(Section(heading="", content=block))

    if not sections:
        sections = [Section(heading="", content=text)]

    return IngestionResult(
        document_id=str(uuid.uuid4()),
        title=title,
        sections=sections,
        raw_text=text,
        source_type="text",
        page_count=0,
        word_count=len(text.split()),
        trace=[
            TraceEntry(
                agent="ingestion",
                action=f"Parsed text input: {len(sections)} sections, {len(text.split())} words",
                timestamp=datetime.now(timezone.utc).isoformat(),
                elapsed="0.1s",
            )
        ],
    )


# ---------------------------------------------------------------------------
# Tool 1: diagnose_accessibility
# ---------------------------------------------------------------------------

@mcp.tool()
def diagnose_accessibility(
    document_text: str,
    document_title: str = "Untitled Document",
) -> str:
    """Analyze a document for accessibility barriers. Returns a score (0-100) and
    a list of issues with severity levels. Use this to understand what makes a
    document inaccessible for students with disabilities."""
    try:
        # Step 1: Ingest the text
        ingestion_result = _text_to_ingestion(document_text, document_title)

        # Step 2: Run diagnosis via Bedrock
        diagnosis_result = diagnose(ingestion_result)

        # Step 3: Determine recommended profile
        disability_counts = {}
        for issue in diagnosis_result.issues:
            for d in issue.affected_disabilities:
                disability_counts[d] = disability_counts.get(d, 0) + 1
        recommended = max(disability_counts, key=disability_counts.get) if disability_counts else "dyslexia"
        profile_labels = {
            "dyslexia": "Dyslexia",
            "low_vision": "Low Vision",
            "cognitive_adhd": "Cognitive/ADHD",
            "screen_reader": "Screen Reader",
        }

        # Step 4: Format output
        issues_text = ""
        for issue in diagnosis_result.issues:
            issues_text += f"- [{issue.severity.upper()}] {issue.type.replace('_', ' ')}: {issue.description}\n"

        if not issues_text:
            issues_text = "- No issues detected\n"

        return (
            f"ACCESSIBILITY DIAGNOSIS REPORT\n"
            f"==============================\n"
            f"Document: {document_title}\n"
            f"Overall Score: {diagnosis_result.overall_score}/100\n"
            f"Issues Found: {diagnosis_result.total_issues}\n\n"
            f"ISSUES:\n{issues_text}\n"
            f"READABILITY STATS:\n"
            f"- Reading level: {diagnosis_result.readability.reading_level}\n"
            f"- Average sentence length: {diagnosis_result.readability.avg_sentence_length} words\n"
            f"- Word count: {ingestion_result.word_count}\n"
            f"- Section count: {len(ingestion_result.sections)}\n\n"
            f"RECOMMENDATION: This document would benefit most from "
            f"{profile_labels.get(recommended, recommended)} transformation."
        )

    except Exception as e:
        return (
            f"ERROR: Accessibility diagnosis failed.\n"
            f"Reason: {str(e)}\n"
            f"Please check that AWS credentials are configured and Bedrock is accessible."
        )


# ---------------------------------------------------------------------------
# Tool 2: transform_document
# ---------------------------------------------------------------------------

@mcp.tool()
def transform_document(
    document_text: str,
    disability_profile: str,
    document_title: str = "Untitled Document",
) -> str:
    """Transform a document for a specific disability profile. Rewrites the content
    to be accessible for students with the specified disability. Available profiles:
    dyslexia, low_vision, cognitive_adhd, screen_reader."""
    try:
        valid_profiles = {"dyslexia", "low_vision", "cognitive_adhd", "screen_reader"}
        if disability_profile not in valid_profiles:
            return f"ERROR: Invalid profile '{disability_profile}'. Must be one of: {', '.join(sorted(valid_profiles))}"

        # Step 1: Ingest
        ingestion_result = _text_to_ingestion(document_text, document_title)

        # Step 2: Diagnose (needed for before score)
        diagnosis_result = diagnose(ingestion_result)

        # Step 3: Transform
        transform_result = transform(ingestion_result, disability_profile, diagnosis_result)

        # Step 4: Update steering file
        try:
            scan_data = {
                "overall_score": diagnosis_result.overall_score,
                "score_after": transform_result.accessibility_score_after,
                "transformations_applied": transform_result.transformations_applied,
                "document_title": document_title,
                "word_count": ingestion_result.word_count,
            }
            update_steering(scan_data, disability_profile)
        except Exception:
            pass  # Non-fatal

        # Step 5: Format output
        transformations_text = ""
        for t in transform_result.transformations_applied:
            transformations_text += f"- {t}\n"

        transformed_content = ""
        for section in transform_result.transformed_sections:
            if section.heading:
                transformed_content += f"\n## {section.heading}\n\n"
            transformed_content += f"{section.content}\n\n"

        improvement = transform_result.accessibility_score_after - diagnosis_result.overall_score
        style = transform_result.style_recommendations

        return (
            f"ACCESSIBLE TRANSFORMATION COMPLETE\n"
            f"====================================\n"
            f"Document: {document_title}\n"
            f"Profile: {disability_profile}\n"
            f"Score: {diagnosis_result.overall_score}/100 → "
            f"{transform_result.accessibility_score_after}/100 "
            f"(+{improvement} points)\n\n"
            f"TRANSFORMATIONS APPLIED:\n{transformations_text}\n"
            f"STYLE RECOMMENDATIONS:\n"
            f"- Font: {style.font}\n"
            f"- Size: {style.font_size}\n"
            f"- Line Spacing: {style.line_spacing}\n\n"
            f"TRANSFORMED CONTENT:\n"
            f"---\n{transformed_content.strip()}\n---\n\n"
            f"Steering file updated at .kiro/steering.md"
        )

    except Exception as e:
        return (
            f"ERROR: Document transformation failed.\n"
            f"Reason: {str(e)}\n"
            f"Please check that AWS credentials are configured and Bedrock is accessible."
        )


# ---------------------------------------------------------------------------
# Tool 3: diagnose_pdf
# ---------------------------------------------------------------------------

@mcp.tool()
def diagnose_pdf(file_path: str) -> str:
    """Analyze a PDF file for accessibility barriers. Extracts text from the PDF
    using pdfplumber, then runs the same diagnosis as diagnose_accessibility.
    Provide the full or relative path to the PDF file."""
    try:
        import pdfplumber
        import re

        pdf_path = Path(file_path).expanduser().resolve()
        if not pdf_path.exists():
            return f"ERROR: File not found: {file_path}"
        if not pdf_path.suffix.lower() == ".pdf":
            return f"ERROR: Not a PDF file: {file_path}"

        # Extract text with pdfplumber
        all_text = []
        sections = []
        page_count = 0

        with pdfplumber.open(pdf_path) as pdf:
            page_count = len(pdf.pages)
            for page in pdf.pages:
                text = page.extract_text() or ""
                all_text.append(text)

        raw_text = "\n".join(all_text).strip()
        if not raw_text:
            return f"ERROR: No readable text found in {pdf_path.name}. The PDF may be scanned/image-only."

        word_count = len(raw_text.split())
        title = pdf_path.stem.replace("_", " ").replace("-", " ")

        # Build ingestion result from extracted text
        ingestion_result = _text_to_ingestion(raw_text, title)
        ingestion_result.source_type = "pdf"
        ingestion_result.page_count = page_count

        # Run diagnosis
        diagnosis_result = diagnose(ingestion_result)

        # Determine recommended profile
        disability_counts = {}
        for issue in diagnosis_result.issues:
            for d in issue.affected_disabilities:
                disability_counts[d] = disability_counts.get(d, 0) + 1
        recommended = max(disability_counts, key=disability_counts.get) if disability_counts else "dyslexia"
        profile_labels = {
            "dyslexia": "Dyslexia", "low_vision": "Low Vision",
            "cognitive_adhd": "Cognitive/ADHD", "screen_reader": "Screen Reader",
        }

        issues_text = ""
        for issue in diagnosis_result.issues:
            issues_text += f"- [{issue.severity.upper()}] {issue.type.replace('_', ' ')}: {issue.description}\n"
        if not issues_text:
            issues_text = "- No issues detected\n"

        return (
            f"ACCESSIBILITY DIAGNOSIS REPORT (PDF)\n"
            f"=====================================\n"
            f"File: {pdf_path.name}\n"
            f"Pages: {page_count}\n"
            f"Words: {word_count}\n"
            f"Overall Score: {diagnosis_result.overall_score}/100\n"
            f"Issues Found: {diagnosis_result.total_issues}\n\n"
            f"ISSUES:\n{issues_text}\n"
            f"READABILITY STATS:\n"
            f"- Reading level: {diagnosis_result.readability.reading_level}\n"
            f"- Average sentence length: {diagnosis_result.readability.avg_sentence_length} words\n\n"
            f"RECOMMENDATION: This document would benefit most from "
            f"{profile_labels.get(recommended, recommended)} transformation.\n\n"
            f"To transform this PDF, copy the extracted text and use the transform_document tool."
        )

    except Exception as e:
        return (
            f"ERROR: PDF diagnosis failed.\n"
            f"Reason: {str(e)}\n"
            f"Please check the file path and that pdfplumber is installed."
        )


# ---------------------------------------------------------------------------
# Tool 3: list_disability_profiles
# ---------------------------------------------------------------------------

@mcp.tool()
def list_disability_profiles() -> str:
    """List all available disability profiles and what each one does.
    Use this to understand which profile to recommend for a given document."""
    return (
        "AVAILABLE DISABILITY PROFILES\n"
        "==============================\n\n"
        "1. dyslexia\n"
        "   - Simplifies sentences to 15 words or fewer\n"
        "   - Replaces technical jargon with plain language\n"
        "   - Uses OpenDyslexic font, 16px, 1.8 line spacing\n"
        "   - Highlights key terms in callout blocks\n"
        "   - Adds bold headings every 2-3 paragraphs\n\n"
        "2. low_vision\n"
        "   - Increases font size to 22px with 2.0 line spacing\n"
        "   - Uses high-contrast system-ui font\n"
        "   - Limits sentence length to 20 words\n"
        "   - Removes visual clutter and decorative elements\n\n"
        "3. cognitive_adhd\n"
        "   - Adds TL;DR summaries at the top of each section\n"
        "   - Numbers all sections sequentially\n"
        "   - Breaks content into short, scannable chunks\n"
        "   - Uses structured output format with clear hierarchy\n\n"
        "4. screen_reader\n"
        "   - Adds ARIA-compatible document outline\n"
        "   - Provides descriptive alt text for all figures\n"
        "   - Linearizes content for sequential reading\n"
        "   - Adds navigation landmarks between sections"
    )


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    mcp.run(transport="stdio")
