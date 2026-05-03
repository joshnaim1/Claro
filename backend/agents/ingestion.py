"""Ingestion Agent — Extracts text from PDFs, URLs, or raw text.

Accepts three input types and normalizes them into IngestionResult.
This agent does NOT call Bedrock — it runs locally.
"""

import io
import re
import time
from datetime import datetime, timezone
from uuid import uuid4

import pdfplumber
import requests
from bs4 import BeautifulSoup
from fastapi import HTTPException, UploadFile

from models import IngestionResult, Section, TraceEntry


async def ingest(
    file: UploadFile | None = None,
    url: str | None = None,
    text: str | None = None,
) -> IngestionResult:
    """Extract content from PDF (pdfplumber), URL (requests+BS4), or raw text.

    Returns IngestionResult with title, sections, raw_text, metadata, and trace.
    Exactly one of file, url, or text must be provided.
    """
    start = time.time()
    trace: list[TraceEntry] = []

    def _trace(action: str) -> None:
        elapsed = time.time() - start
        trace.append(
            TraceEntry(
                agent="ingestion",
                action=action,
                timestamp=datetime.now(timezone.utc).isoformat(),
                elapsed=f"{elapsed:.1f}s",
            )
        )

    # --- Validate input ---
    if not file and not url and not text:
        raise HTTPException(
            status_code=400,
            detail="Please provide a PDF file, URL, or text to analyze",
        )

    # --- PDF path ---
    if file is not None:
        return await _ingest_pdf(file, start, trace, _trace)

    # --- URL path ---
    if url is not None:
        return _ingest_url(url, start, trace, _trace)

    # --- Text path ---
    return _ingest_text(text, start, trace, _trace)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# PDF extraction
# ---------------------------------------------------------------------------

async def _ingest_pdf(
    file: UploadFile,
    start: float,
    trace: list[TraceEntry],
    _trace,
) -> IngestionResult:
    _trace("Receiving uploaded PDF file")

    try:
        file_bytes = await file.read()
        pdf_stream = io.BytesIO(file_bytes)
    except Exception as exc:
        raise HTTPException(
            status_code=422,
            detail=f"Unable to read this PDF. It may be scanned or corrupted. ({exc})",
        )

    _trace("Extracting text from PDF with pdfplumber")

    try:
        sections: list[Section] = []
        all_text_parts: list[str] = []
        page_count = 0
        image_ref_count = 0

        with pdfplumber.open(pdf_stream) as pdf:
            page_count = len(pdf.pages)

            for page_num, page in enumerate(pdf.pages, 1):
                page_text = page.extract_text() or ""
                all_text_parts.append(page_text)

                # Extract tables as text
                tables = page.extract_tables() or []
                table_texts: list[str] = []
                for table in tables:
                    rows = []
                    for row in table:
                        cells = [str(c) if c else "" for c in row]
                        rows.append(" | ".join(cells))
                    table_texts.append("\n".join(rows))

                if table_texts:
                    all_text_parts.extend(table_texts)

                # Count image references
                image_ref_count += len(
                    re.findall(r"\[(?:Figure|Image|Fig\.)", page_text)
                )

                # Build sections from page text
                page_sections = _detect_pdf_sections(page_text, page_num)
                sections.extend(page_sections)

                # Add table sections
                for i, tt in enumerate(table_texts):
                    sections.append(
                        Section(
                            heading=f"Table (Page {page_num})",
                            content=tt,
                        )
                    )

    except Exception as exc:
        raise HTTPException(
            status_code=422,
            detail=f"Unable to read this PDF. It may be scanned or corrupted. ({exc})",
        )

    raw_text = "\n".join(all_text_parts).strip()

    if not raw_text:
        raise HTTPException(
            status_code=422,
            detail="No readable text found in this document.",
        )

    # Ensure at least one section
    if not sections:
        sections = [Section(heading="Document", content=raw_text)]

    title = _derive_title_from_sections(sections, raw_text)
    word_count = len(raw_text.split())

    if image_ref_count > 0:
        _trace(f"Found {image_ref_count} image reference(s) in PDF")

    _trace(f"Extracted {page_count} page(s), {word_count} words")

    return IngestionResult(
        document_id=str(uuid4()),
        title=title,
        sections=sections,
        raw_text=raw_text,
        source_type="pdf",
        page_count=page_count,
        word_count=word_count,
        trace=trace,
    )


def _detect_pdf_sections(page_text: str, page_num: int) -> list[Section]:
    """Try to detect headings in PDF text.

    Heuristic: a short line (< 80 chars) followed by longer content
    is likely a heading.
    """
    lines = page_text.split("\n")
    sections: list[Section] = []
    current_heading = ""
    current_content_lines: list[str] = []

    for i, line in enumerate(lines):
        stripped = line.strip()
        if not stripped:
            continue

        # Heuristic: short line followed by longer content → heading
        is_heading = (
            len(stripped) < 80
            and not stripped.endswith(".")
            and (
                i + 1 < len(lines)
                and len(lines[i + 1].strip()) > len(stripped)
            )
        )

        if is_heading and current_content_lines:
            # Flush previous section
            sections.append(
                Section(
                    heading=current_heading,
                    content="\n".join(current_content_lines).strip(),
                )
            )
            current_heading = stripped
            current_content_lines = []
        elif is_heading:
            current_heading = stripped
        else:
            current_content_lines.append(stripped)

    # Flush remaining content
    if current_content_lines:
        sections.append(
            Section(
                heading=current_heading or f"Page {page_num}",
                content="\n".join(current_content_lines).strip(),
            )
        )

    return sections


# ---------------------------------------------------------------------------
# URL extraction
# ---------------------------------------------------------------------------

def _ingest_url(
    url: str,
    start: float,
    trace: list[TraceEntry],
    _trace,
) -> IngestionResult:
    _trace(f"Fetching URL: {url}")

    try:
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
    except requests.exceptions.Timeout:
        raise HTTPException(
            status_code=422,
            detail="The URL took too long to respond. Please try again.",
        )
    except requests.exceptions.RequestException as exc:
        status = getattr(getattr(exc, "response", None), "status_code", "N/A")
        raise HTTPException(
            status_code=422,
            detail=f"Could not fetch URL (HTTP {status}). Please check the link.",
        )

    _trace("Parsing HTML with BeautifulSoup")

    soup = BeautifulSoup(resp.text, "html.parser")

    # Extract title
    title_tag = soup.find("title")
    title = title_tag.get_text(strip=True) if title_tag else url

    # Extract content preserving heading hierarchy
    sections: list[Section] = []
    current_heading = ""
    current_content_lines: list[str] = []
    image_refs_missing_alt: list[str] = []

    # Gather relevant elements in document order
    target_tags = {"p", "h1", "h2", "h3", "h4", "h5", "h6", "li", "table"}
    for element in soup.find_all(target_tags):
        tag_name = element.name

        if tag_name in ("h1", "h2", "h3", "h4", "h5", "h6"):
            # Flush previous section
            if current_content_lines:
                sections.append(
                    Section(
                        heading=current_heading,
                        content="\n".join(current_content_lines).strip(),
                    )
                )
                current_content_lines = []
            current_heading = element.get_text(strip=True)

        elif tag_name == "table":
            table_text = _extract_table_text(element)
            if table_text:
                current_content_lines.append(table_text)

        else:
            el_text = element.get_text(strip=True)
            if el_text:
                current_content_lines.append(el_text)

    # Flush remaining
    if current_content_lines:
        sections.append(
            Section(
                heading=current_heading,
                content="\n".join(current_content_lines).strip(),
            )
        )

    # Note image references, especially those missing alt text
    for img in soup.find_all("img"):
        alt = img.get("alt", "")
        src = img.get("src", "unknown")
        if not alt or not alt.strip():
            image_refs_missing_alt.append(src)

    raw_text = "\n".join(s.content for s in sections).strip()

    if not raw_text:
        raise HTTPException(
            status_code=422,
            detail="No readable text found in this document.",
        )

    word_count = len(raw_text.split())

    if image_refs_missing_alt:
        _trace(
            f"Found {len(image_refs_missing_alt)} image(s) missing alt text"
        )

    _trace(f"Extracted {len(sections)} section(s), {word_count} words from URL")

    return IngestionResult(
        document_id=str(uuid4()),
        title=title,
        sections=sections,
        raw_text=raw_text,
        source_type="url",
        page_count=0,
        word_count=word_count,
        trace=trace,
    )


def _extract_table_text(table_element) -> str:
    """Convert an HTML table element to a plain-text representation."""
    rows = []
    for tr in table_element.find_all("tr"):
        cells = [
            td.get_text(strip=True)
            for td in tr.find_all(["th", "td"])
        ]
        if cells:
            rows.append(" | ".join(cells))
    return "\n".join(rows)


# ---------------------------------------------------------------------------
# Text extraction
# ---------------------------------------------------------------------------

def _ingest_text(
    text: str,
    start: float,
    trace: list[TraceEntry],
    _trace,
) -> IngestionResult:
    _trace("Parsing pasted text input")

    text = text.strip()
    if not text:
        raise HTTPException(
            status_code=422,
            detail="No readable text found in this document.",
        )

    # Split on double newlines for sections
    blocks = re.split(r"\n\s*\n", text)
    blocks = [b.strip() for b in blocks if b.strip()]

    # Use first non-empty line as title
    first_line = blocks[0].split("\n")[0].strip() if blocks else "Untitled"
    title = first_line

    sections: list[Section] = []
    for i, block in enumerate(blocks):
        lines = block.split("\n")
        if i == 0:
            # First block: first line is title, rest is content
            content = "\n".join(lines[1:]).strip() if len(lines) > 1 else lines[0]
            sections.append(Section(heading=title, content=content))
        else:
            # Subsequent blocks: use first line as heading if short
            if len(lines) > 1 and len(lines[0]) < 80:
                sections.append(
                    Section(
                        heading=lines[0].strip(),
                        content="\n".join(lines[1:]).strip(),
                    )
                )
            else:
                sections.append(
                    Section(heading="", content=block)
                )

    raw_text = text
    word_count = len(raw_text.split())

    _trace(f"Parsed {len(sections)} section(s), {word_count} words from text")

    return IngestionResult(
        document_id=str(uuid4()),
        title=title,
        sections=sections,
        raw_text=raw_text,
        source_type="text",
        page_count=0,
        word_count=word_count,
        trace=trace,
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _derive_title_from_sections(
    sections: list[Section], raw_text: str
) -> str:
    """Pick the best title from extracted sections or raw text."""
    for s in sections:
        if s.heading and s.heading.strip():
            return s.heading.strip()
    # Fallback: first line of raw text
    first_line = raw_text.split("\n")[0].strip()
    return first_line[:120] if first_line else "Untitled Document"
