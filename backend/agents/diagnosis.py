"""Diagnosis Agent — Analyzes document content for accessibility barriers.

Sends extracted content to Amazon Bedrock (Claude) for accessibility analysis.
Returns a scored report with issues categorized by severity, readability stats,
and an overall accessibility score.
"""

import json
import re
import time
from datetime import datetime, timezone

from fastapi import HTTPException

from bedrock_client import BedrockError, call_bedrock
from models import (
    DiagnosisResult,
    IngestionResult,
    Issue,
    ReadabilityStats,
    SeveritySummary,
    TraceEntry,
)


# ---------------------------------------------------------------------------
# System prompt for the accessibility auditor
# ---------------------------------------------------------------------------

_SYSTEM_PROMPT = """\
You are an expert document accessibility auditor. Your job is to analyze \
document content and identify accessibility barriers that affect students \
with disabilities across four profiles: Dyslexia, Low Vision, Cognitive/ADHD, \
and Screen Reader users.

Evaluate the document for the following accessibility issues:

1. **Missing alt text** — Images, figures, or visual content referenced without \
descriptions.
2. **Heading hierarchy violations** — Skipped heading levels (e.g., H1 to H3), \
bold text used as headings instead of proper heading tags.
3. **Low color contrast** — Any mentions of color usage that suggest poor contrast \
ratios.
4. **Dense paragraph blocks** — Paragraphs exceeding 150 words without visual \
breaks or sub-sections.
5. **Complex sentence structure** — Sentences with Flesch-Kincaid grade level \
above 12, overly long or nested sentences.
6. **Untagged or unlabeled tables** — Tables without headers, captions, or \
proper structure.
7. **Missing document language declaration** — No indication of document language.
8. **Broken or non-linear reading order** — Content that would be confusing when \
read sequentially by a screen reader.
9. **Jargon density** — Heavy use of technical terms without definitions or \
glossary.
10. **Missing captions or descriptions** — Visual content (charts, diagrams, \
images) without captions or textual descriptions.

For each issue found, assign a severity level:
- **critical**: Completely blocks access for one or more disability profiles.
- **high**: Significantly impairs usability for one or more profiles.
- **medium**: Causes moderate difficulty but content is still partially usable.
- **low**: Minor inconvenience, best-practice recommendation.

Calculate an overall accessibility score from 0 (completely inaccessible) to \
100 (fully accessible). A typical inaccessible academic document scores 15-30.

Calculate readability statistics:
- reading_level: e.g., "College", "Grade 12", "Graduate"
- avg_sentence_length: average number of words per sentence
- avg_word_length: average number of characters per word

Respond with ONLY valid JSON matching this exact schema. No markdown, no \
preamble, no explanation.

Example output:
{
  "overall_score": 23,
  "total_issues": 8,
  "issues": [
    {
      "id": "issue-1",
      "type": "missing_headings",
      "severity": "critical",
      "count": 1,
      "description": "Document lacks proper heading structure",
      "affected_disabilities": ["screen_reader", "cognitive_adhd"],
      "location": "entire document"
    }
  ],
  "severity_summary": {
    "critical": 2,
    "high": 3,
    "medium": 2,
    "low": 1
  },
  "readability": {
    "reading_level": "College",
    "avg_sentence_length": 28.5,
    "avg_word_length": 5.2
  }
}"""


# ---------------------------------------------------------------------------
# Helper: extract JSON from potentially wrapped response
# ---------------------------------------------------------------------------

def _extract_json(text: str) -> str:
    """Strip markdown code fences and preamble from a Bedrock response.

    Claude sometimes wraps JSON in ```json ... ``` despite being told not to.
    This extracts the JSON object regardless of wrapping.
    Also attempts to repair truncated JSON by closing open braces/brackets.
    """
    text = text.strip()

    # Try to find JSON inside markdown code fences
    fence_match = re.search(r"```(?:json)?\s*\n?(.*?)\n?\s*```", text, re.DOTALL)
    if fence_match:
        text = fence_match.group(1).strip()
    else:
        # Try to find a JSON object by locating first { and last }
        first_brace = text.find("{")
        if first_brace != -1:
            text = text[first_brace:]

    # Try parsing as-is first
    try:
        json.loads(text)
        return text
    except json.JSONDecodeError:
        pass

    # Attempt to repair truncated JSON by closing open structures
    # Count unclosed braces and brackets
    open_braces = text.count("{") - text.count("}")
    open_brackets = text.count("[") - text.count("]")

    # Remove any trailing incomplete key-value pair (ends with comma or colon)
    repaired = text.rstrip()
    # Strip trailing comma
    if repaired.endswith(","):
        repaired = repaired[:-1]
    # Strip incomplete string value
    if repaired.count('"') % 2 != 0:
        # Find last complete quote pair
        last_quote = repaired.rfind('"')
        if last_quote > 0:
            second_last = repaired.rfind('"', 0, last_quote)
            if second_last >= 0:
                repaired = repaired[:last_quote + 1]

    # Close open brackets and braces
    repaired += "]" * max(0, open_brackets)
    repaired += "}" * max(0, open_braces)

    return repaired


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def diagnose(content: IngestionResult) -> DiagnosisResult:
    """Analyze content via Bedrock for accessibility barriers.

    Parameters
    ----------
    content:
        The IngestionResult produced by the Ingestion Agent.

    Returns
    -------
    DiagnosisResult
        Scored report with issues, severity summary, readability stats, and trace.

    Raises
    ------
    HTTPException 400
        If the content has fewer than 10 words.
    HTTPException 502
        If the Bedrock API call fails.
    HTTPException 500
        If the Bedrock response cannot be parsed as valid JSON.
    """
    start = time.time()
    trace: list[TraceEntry] = []

    def _trace(action: str) -> None:
        elapsed = time.time() - start
        trace.append(
            TraceEntry(
                agent="diagnosis",
                action=action,
                timestamp=datetime.now(timezone.utc).isoformat(),
                elapsed=f"{elapsed:.1f}s",
            )
        )

    # ------------------------------------------------------------------
    # Step 1: Validate word count
    # ------------------------------------------------------------------
    _trace("Checking document content length")

    word_count = len(content.raw_text.split())
    if word_count < 10:
        raise HTTPException(
            status_code=400,
            detail="Insufficient content for analysis. Please provide a document with at least 10 words.",
        )

    _trace(f"Document has {word_count} words — sufficient for analysis")

    # ------------------------------------------------------------------
    # Step 2: Build user message from IngestionResult
    # ------------------------------------------------------------------
    _trace("Preparing document content for accessibility analysis")

    user_message_parts: list[str] = []
    user_message_parts.append(f"Document Title: {content.title}")
    user_message_parts.append("")

    # Cap sections: first 4 sections, each max 400 chars
    sections_to_send = content.sections[:4]
    if sections_to_send:
        user_message_parts.append("=== Document Sections ===")
        for i, section in enumerate(sections_to_send, 1):
            heading_label = section.heading if section.heading else "(no heading)"
            user_message_parts.append(f"\n--- Section {i}: {heading_label} ---")
            section_text = section.content[:400]
            if len(section.content) > 400:
                section_text += "..."
            user_message_parts.append(section_text)
        user_message_parts.append("")

    # Cap raw_text to 2000 chars — first 2000 chars contain enough evidence
    raw_text_capped = content.raw_text[:2000]
    if len(content.raw_text) > 2000:
        raw_text_capped += "... [truncated]"
    user_message_parts.append("=== Raw Text Sample ===")
    user_message_parts.append(raw_text_capped)

    user_message = "\n".join(user_message_parts)

    # ------------------------------------------------------------------
    # Step 3: Call Bedrock
    # ------------------------------------------------------------------
    _trace("Analyzing accessibility barriers via Bedrock")

    try:
        raw_response = call_bedrock(
            system_prompt=_SYSTEM_PROMPT,
            user_message=user_message,
            max_tokens=2500,
        )
    except BedrockError as exc:
        _trace(f"Error: Bedrock call failed — {exc}")
        raise HTTPException(
            status_code=502,
            detail="Bedrock service unavailable, please try again",
        ) from exc

    _trace("Received response from Bedrock")

    # ------------------------------------------------------------------
    # Step 4: Parse JSON response
    # ------------------------------------------------------------------
    _trace("Parsing diagnosis response")

    try:
        # Strip markdown code fences if Bedrock wrapped the JSON
        cleaned = _extract_json(raw_response)
        data = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        _trace(f"Error: Failed to parse Bedrock response as JSON — {exc}")
        print(f"[Diagnosis] Raw Bedrock response:\n{raw_response[:500]}")
        raise HTTPException(
            status_code=500,
            detail="Failed to parse diagnosis response from AI model.",
        ) from exc

    # ------------------------------------------------------------------
    # Step 5: Build DiagnosisResult
    # ------------------------------------------------------------------
    try:
        issues = [
            Issue(
                id=issue.get("id", f"issue-{i}"),
                type=issue.get("type", "unknown"),
                severity=issue.get("severity", "medium"),
                count=issue.get("count", 1),
                description=issue.get("description", ""),
                affected_disabilities=issue.get("affected_disabilities", []),
                location=issue.get("location", "unknown"),
            )
            for i, issue in enumerate(data.get("issues", []), 1)
        ]

        severity_data = data.get("severity_summary", {})
        severity_summary = SeveritySummary(
            critical=severity_data.get("critical", 0),
            high=severity_data.get("high", 0),
            medium=severity_data.get("medium", 0),
            low=severity_data.get("low", 0),
        )

        readability_data = data.get("readability", {})
        readability = ReadabilityStats(
            reading_level=readability_data.get("reading_level", "Unknown"),
            avg_sentence_length=float(readability_data.get("avg_sentence_length", 0.0)),
            avg_word_length=float(readability_data.get("avg_word_length", 0.0)),
        )

        overall_score = int(data.get("overall_score", 0))
        # Clamp score to 0-100
        overall_score = max(0, min(100, overall_score))

        total_issues = int(data.get("total_issues", len(issues)))

        _trace(
            f"Diagnosis complete — score: {overall_score}/100, "
            f"{total_issues} issue(s) found"
        )

        return DiagnosisResult(
            document_id=content.document_id,
            overall_score=overall_score,
            total_issues=total_issues,
            issues=issues,
            severity_summary=severity_summary,
            readability=readability,
            trace=trace,
        )

    except (KeyError, TypeError, ValueError) as exc:
        _trace(f"Error: Failed to build diagnosis result — {exc}")
        raise HTTPException(
            status_code=500,
            detail="Failed to parse diagnosis response from AI model.",
        ) from exc
