"""Transformation Agent — Rewrites content using profile-specific accessibility rules.

Sends extracted content to Amazon Bedrock (Claude) with a profile-specific system
prompt that defines transformation rules for one of four disability profiles:
Dyslexia, Low Vision, Cognitive/ADHD, or Screen Reader.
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
    Section,
    StyleRecommendations,
    TraceEntry,
    TransformationResult,
)


# ---------------------------------------------------------------------------
# Valid profiles
# ---------------------------------------------------------------------------

VALID_PROFILES = {"dyslexia", "low_vision", "cognitive_adhd", "screen_reader"}


# ---------------------------------------------------------------------------
# JSON output instruction (appended to every profile prompt)
# ---------------------------------------------------------------------------

_JSON_INSTRUCTION = """\

Respond with ONLY valid JSON matching this exact schema. No markdown, no \
preamble, no explanation.

Example output:
{
  "transformed_sections": [
    {"heading": "Section Title", "content": "Transformed text content"}
  ],
  "accessibility_score_after": 87,
  "transformations_applied": ["Simplified sentence structure", "Added headings"],
  "style_recommendations": {
    "font": "OpenDyslexic, Comic Sans MS, sans-serif",
    "font_size": "16px",
    "line_spacing": "1.8",
    "background": "#1a1a1a"
  }
}"""


# ---------------------------------------------------------------------------
# Profile-specific system prompts
# ---------------------------------------------------------------------------

_DYSLEXIA_PROMPT = """\
You are an expert document accessibility transformer specializing in \
dyslexia-friendly content. Your job is to rewrite and restructure the \
provided document content so it is fully accessible for students with dyslexia.

Apply ALL of the following transformation rules:

1. **Sentence simplification** — Break every sentence longer than 15 words \
into shorter sentences. No sentence in the output should exceed 15 words.
2. **Plain language** — Replace jargon and technical terms with plain language \
equivalents. The first time a term is simplified, include the original term \
in parentheses, e.g. "breaking apart (dissociation)".
3. **Chunked paragraphs with headings** — Add a bold heading before every \
2-3 paragraphs to create clear visual anchors.
4. **Key term highlighting** — Highlight key terms, definitions, and formulas \
by placing them in callout blocks (e.g. "> **Key Term:** ...").
5. **Style recommendations** — Always recommend: font="OpenDyslexic, Comic \
Sans MS, sans-serif", font_size="16px", line_spacing="1.8", \
background="#1a1a1a".

Transform every section of the document. Preserve all factual content — \
do not remove information, only restructure it.

Calculate the accessibility_score_after based ONLY on issues Dyslexia \
addresses: sentence complexity, readability, paragraph density, and heading \
structure. Dyslexia does NOT fix missing alt text or table headers. \
Expected score range: 80-88.""" + _JSON_INSTRUCTION

_LOW_VISION_PROMPT = """\
You are an expert document accessibility transformer specializing in \
low-vision-friendly content. Your job is to rewrite and restructure the \
provided document content so it is fully accessible for students with low vision.

Apply ALL of the following transformation rules:

1. **Essential information only** — Simplify all content to essential \
information. Remove decorative or redundant text.
2. **Verbose image descriptions** — Generate detailed, verbose descriptions \
(50-100 words) for every image, figure, or diagram referenced in the content.
3. **High contrast** — Recommend a high contrast color scheme (black text on \
white background, minimum 7:1 contrast ratio).
4. **Simplified layout** — Remove decorative elements. Simplify tables to \
key data only. Use linear, single-column layout.
5. **Large font** — Recommend minimum 22px font size.
6. **Style recommendations** — Always recommend: font="system-ui, sans-serif", \
font_size="22px", line_spacing="2.0", background="#000000".

Calculate the accessibility_score_after based ONLY on issues Low Vision \
addresses: font size, contrast, layout simplification, and image descriptions. \
Low Vision does NOT fix sentence complexity or navigation structure. \
Expected score range: 75-85.""" + _JSON_INSTRUCTION

_COGNITIVE_ADHD_PROMPT = """\
You are an expert document accessibility transformer specializing in \
cognitive/ADHD-friendly content. Your job is to rewrite and restructure the \
provided document content so it is fully accessible for students with \
cognitive disabilities or ADHD.

Apply ALL of the following transformation rules:

1. **TL;DR summary** — Generate a 2-3 sentence TL;DR summary and place it \
at the very top as the first section.
2. **Numbered sections with headers** — Break content into numbered sections \
with clear, descriptive headers.
3. **Chunked content** — Chunk all content into blocks of 3 sentences maximum. \
No paragraph should exceed 3 sentences.
4. **Key concept callouts** — Add "Key concept" and "Key formula" callout \
boxes for important ideas and equations (e.g. "> **Key Concept:** ...").
5. **Reading time** — Add estimated reading time per section in the heading \
(e.g. "Section 1: Introduction (~2 min read)").
6. **Strip tangential info** — Remove tangential information and keep only \
core concepts.
7. **Style recommendations** — Always recommend: font="system-ui, sans-serif", \
font_size="16px", line_spacing="1.6", background="#1a1a1a".

Calculate the accessibility_score_after based ONLY on issues Cognitive/ADHD \
addresses: content chunking, TL;DR summaries, numbered sections, and reading \
time. Cognitive/ADHD does NOT fix missing alt text or color contrast. \
Expected score range: 82-90.""" + _JSON_INSTRUCTION

_SCREEN_READER_PROMPT = """\
You are an expert document accessibility transformer specializing in \
screen-reader-friendly content. Rewrite the document so it is fully \
accessible for students who use screen readers.

Apply these transformation rules:

1. **Document outline** — Generate a brief outline at the top (section titles only, no descriptions).
2. **Alt text** — Write concise alt text (20 words maximum) for every image or figure referenced.
3. **Table headers** — Add column header labels for any table data.
4. **Linear layout** — Rewrite any complex layouts into simple sequential paragraphs.
5. **Style recommendations** — font="system-ui, sans-serif", font_size="16px", line_spacing="1.5", background="#1a1a1a".

Calculate the accessibility_score_after based ONLY on issues this profile \
addresses: navigation structure, alt text, table headers, and reading order. \
Screen Reader does NOT fix visual density or sentence complexity. \
Expected score range: 85-95.\
""" + _JSON_INSTRUCTION


_PROFILE_PROMPTS: dict[str, str] = {
    "dyslexia": _DYSLEXIA_PROMPT,
    "low_vision": _LOW_VISION_PROMPT,
    "cognitive_adhd": _COGNITIVE_ADHD_PROMPT,
    "screen_reader": _SCREEN_READER_PROMPT,
}

# Default style recommendations per profile (used as fallback)
_PROFILE_STYLES: dict[str, dict[str, str]] = {
    "dyslexia": {
        "font": "OpenDyslexic, Comic Sans MS, sans-serif",
        "font_size": "16px",
        "line_spacing": "1.8",
        "background": "#1a1a1a",
    },
    "low_vision": {
        "font": "system-ui, sans-serif",
        "font_size": "22px",
        "line_spacing": "2.0",
        "background": "#000000",
    },
    "cognitive_adhd": {
        "font": "system-ui, sans-serif",
        "font_size": "16px",
        "line_spacing": "1.6",
        "background": "#1a1a1a",
    },
    "screen_reader": {
        "font": "system-ui, sans-serif",
        "font_size": "16px",
        "line_spacing": "1.5",
        "background": "#1a1a1a",
    },
}


# ---------------------------------------------------------------------------
# Helper: extract JSON from potentially wrapped response
# ---------------------------------------------------------------------------

def _extract_json(text: str) -> str:
    """Strip markdown code fences and repair truncated JSON from Bedrock."""
    text = text.strip()

    fence_match = re.search(r"```(?:json)?\s*\n?(.*?)\n?\s*```", text, re.DOTALL)
    if fence_match:
        text = fence_match.group(1).strip()
    else:
        first_brace = text.find("{")
        if first_brace != -1:
            text = text[first_brace:]

    # Try parsing as-is
    try:
        json.loads(text)
        return text
    except json.JSONDecodeError:
        pass

    # Repair truncated JSON
    open_braces = text.count("{") - text.count("}")
    open_brackets = text.count("[") - text.count("]")

    repaired = text.rstrip()
    if repaired.endswith(","):
        repaired = repaired[:-1]
    if repaired.count('"') % 2 != 0:
        last_quote = repaired.rfind('"')
        if last_quote > 0:
            repaired = repaired[:last_quote + 1]

    repaired += "]" * max(0, open_brackets)
    repaired += "}" * max(0, open_braces)

    return repaired


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def transform(
    content: IngestionResult,
    profile: str,
    diagnosis: DiagnosisResult,
) -> TransformationResult:
    """Transform content via Bedrock using profile-specific accessibility rules.

    Parameters
    ----------
    content:
        The IngestionResult produced by the Ingestion Agent (original content).
    profile:
        One of "dyslexia", "low_vision", "cognitive_adhd", "screen_reader".
    diagnosis:
        The DiagnosisResult from the Diagnosis Agent, used for the before score.

    Returns
    -------
    TransformationResult
        Transformed sections, scores, applied transformations, style recs, and trace.

    Raises
    ------
    HTTPException 400
        If the profile name is not one of the four valid profiles.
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
                agent="transformation",
                action=action,
                timestamp=datetime.now(timezone.utc).isoformat(),
                elapsed=f"{elapsed:.1f}s",
            )
        )

    # ------------------------------------------------------------------
    # Step 1: Validate profile
    # ------------------------------------------------------------------
    _trace("Validating disability profile")

    if profile not in VALID_PROFILES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid profile '{profile}'. Must be one of: {', '.join(sorted(VALID_PROFILES))}",
        )

    _trace(f"Profile '{profile}' validated")

    # ------------------------------------------------------------------
    # Step 2: Build user message from IngestionResult
    # ------------------------------------------------------------------
    _trace(f"Preparing content for {profile} transformation")

    user_message_parts: list[str] = []
    user_message_parts.append(f"Document Title: {content.title}")
    user_message_parts.append(f"Total sections: {len(content.sections)}, Word count: {content.word_count}")
    user_message_parts.append("")

    # Scale input based on document size — larger docs get more content sent
    num_sections = len(content.sections)
    if content.word_count > 3000:
        # Large document: send up to 8 sections, 500 chars each
        max_sections = min(num_sections, 8)
        max_chars = 500
    elif content.word_count > 1000:
        # Medium document: send up to 6 sections, 400 chars each
        max_sections = min(num_sections, 6)
        max_chars = 400
    else:
        # Small document (demos): send up to 4 sections, 300 chars each
        max_sections = min(num_sections, 4)
        max_chars = 300

    sections_to_send = content.sections[:max_sections]
    if sections_to_send:
        user_message_parts.append("=== Document Sections ===")
        for i, section in enumerate(sections_to_send, 1):
            heading_label = section.heading if section.heading else "(no heading)"
            user_message_parts.append(f"\n--- Section {i}: {heading_label} ---")
            section_text = section.content[:max_chars]
            if len(section.content) > max_chars:
                section_text += "..."
            user_message_parts.append(section_text)
        user_message_parts.append("")

    user_message = "\n".join(user_message_parts)

    # ------------------------------------------------------------------
    # Step 3: Call Bedrock with profile-specific system prompt
    # ------------------------------------------------------------------
    system_prompt = _PROFILE_PROMPTS[profile]
    _trace(f"Transforming content for {profile} profile via Bedrock")

    # Scale max_tokens based on document size
    if content.word_count > 3000:
        tokens = 4000  # Large docs need more output
    elif content.word_count > 1000:
        tokens = 3000  # Medium docs
    else:
        tokens = 2000  # Small docs (demos)

    # Screen reader always gets extra for alt text
    if profile == 'screen_reader':
        tokens = max(tokens, 3000)

    try:
        raw_response = call_bedrock(
            system_prompt=system_prompt,
            user_message=user_message,
            max_tokens=tokens,
        )
    except BedrockError as exc:
        _trace(f"Error: Bedrock call failed — {exc}")
        raise HTTPException(
            status_code=502,
            detail="Transformation failed, please try again",
        ) from exc

    _trace("Received transformation response from Bedrock")

    # ------------------------------------------------------------------
    # Step 4: Parse JSON response
    # ------------------------------------------------------------------
    _trace("Parsing transformation response")

    try:
        cleaned = _extract_json(raw_response)
        data = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        _trace(f"Error: Failed to parse Bedrock response as JSON — {exc}")
        print(f"[Transformation] Raw Bedrock response ({len(raw_response)} chars):\n{raw_response[:1000]}")
        # Return a minimal valid result instead of crashing
        default_style = _PROFILE_STYLES[profile]
        return TransformationResult(
            document_id=content.document_id,
            profile_applied=profile,
            transformed_sections=[Section(heading="Transformation Error", content=f"The AI response could not be parsed. Raw preview: {raw_response[:200]}...")],
            accessibility_score_before=diagnosis.overall_score,
            accessibility_score_after=diagnosis.overall_score,
            transformations_applied=["Error: response truncated"],
            style_recommendations=StyleRecommendations(**default_style),
            trace=trace,
        )

    # ------------------------------------------------------------------
    # Step 5: Build TransformationResult
    # ------------------------------------------------------------------
    try:
        transformed_sections = [
            Section(
                heading=section.get("heading", ""),
                content=section.get("content", ""),
            )
            for section in data.get("transformed_sections", [])
        ]

        accessibility_score_after = int(data.get("accessibility_score_after", 0))
        accessibility_score_after = max(0, min(100, accessibility_score_after))

        transformations_applied = data.get("transformations_applied", [])

        # Parse style recommendations with profile-specific fallbacks
        default_style = _PROFILE_STYLES[profile]
        style_data = data.get("style_recommendations", {})
        style_recommendations = StyleRecommendations(
            font=style_data.get("font", default_style["font"]),
            font_size=style_data.get("font_size", default_style["font_size"]),
            line_spacing=style_data.get("line_spacing", default_style["line_spacing"]),
            background=style_data.get("background", default_style["background"]),
        )

        accessibility_score_before = diagnosis.overall_score

        _trace(
            f"Transformation complete — score: {accessibility_score_before} → "
            f"{accessibility_score_after}, "
            f"{len(transformations_applied)} transformation(s) applied"
        )

        return TransformationResult(
            document_id=content.document_id,
            profile_applied=profile,
            transformed_sections=transformed_sections,
            accessibility_score_before=accessibility_score_before,
            accessibility_score_after=accessibility_score_after,
            transformations_applied=transformations_applied,
            style_recommendations=style_recommendations,
            trace=trace,
        )

    except (KeyError, TypeError, ValueError) as exc:
        _trace(f"Error: Failed to build transformation result — {exc}")
        print(f"[Transformation] Data keys: {list(data.keys()) if isinstance(data, dict) else type(data)}")
        default_style = _PROFILE_STYLES[profile]
        return TransformationResult(
            document_id=content.document_id,
            profile_applied=profile,
            transformed_sections=[Section(heading="Parse Error", content=str(exc))],
            accessibility_score_before=diagnosis.overall_score,
            accessibility_score_after=diagnosis.overall_score,
            transformations_applied=["Error: malformed response"],
            style_recommendations=StyleRecommendations(**default_style),
            trace=trace,
        )
