"""Profile Agent — Manages the .kiro/steering.md file.

Reads, parses, and updates the steering file that stores the student's
primary disability, preferences, learning history, and session context.
"""

import time
from datetime import datetime, timezone
from pathlib import Path

from fastapi import HTTPException

from models import (
    AccumulatedIntelligence,
    LearningHistory,
    Preferences,
    PrimaryDisability,
    SessionContext,
    SteeringData,
    TraceEntry,
)

# Steering file path — always at project root regardless of working directory
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
STEERING_FILE_PATH = _PROJECT_ROOT / ".kiro" / "steering.md"

# Track last processed document to avoid double-counting profile switches
_last_processed_title = {"title": ""}

# Profile-to-preferences mapping
PROFILE_PREFERENCES: dict[str, dict] = {
    "dyslexia": {
        "font": "OpenDyslexic",
        "size": "16px",
        "spacing": "1.8",
        "sentence_length": "15 words",
        "highlights": True,
    },
    "low_vision": {
        "font": "system-ui sans-serif",
        "size": "22px",
        "spacing": "2.0",
        "sentence_length": "20 words",
        "highlights": False,
    },
    "cognitive_adhd": {
        "font": "system-ui sans-serif",
        "size": "16px",
        "spacing": "1.6",
        "sentence_length": "15 words",
        "highlights": True,
    },
    "screen_reader": {
        "font": "system-ui sans-serif",
        "size": "16px",
        "spacing": "1.5",
        "sentence_length": "20 words",
        "highlights": False,
    },
}


def _default_steering_data() -> SteeringData:
    """Return the default SteeringData used when no steering file exists."""
    return SteeringData(
        primary_disability=PrimaryDisability(type="dyslexia", severity="moderate"),
        preferences=Preferences(
            font="OpenDyslexic",
            size="16px",
            spacing="1.8",
            sentence_length="15 words",
            highlights=True,
        ),
        learning_history=LearningHistory(
            documents_scanned=0,
            last_scan="never",
            avg_score_improvement=0,
            preferred_transformations=[],
            skipped_transformations=[],
        ),
        session_context=SessionContext(
            common_doc_type="unknown",
            subject="general",
            avg_length="unknown",
            output_format="structured",
        ),
        accumulated_intelligence=AccumulatedIntelligence(
            total_documents=0,
            subject_distribution={},
            avg_document_readability=0,
            avg_score_before=0,
            avg_score_after=0,
            most_effective_profile="none",
            most_common_issues=[],
            estimated_user_level="unknown",
            transformation_success_rate=0,
            profile_scores={},
        ),
    )


def _steering_to_markdown(data: SteeringData) -> str:
    """Serialize a SteeringData object to the steering file markdown format."""
    highlights_str = "true" if data.preferences.highlights else "false"
    preferred = (
        str(data.learning_history.preferred_transformations)
        if data.learning_history.preferred_transformations
        else "[]"
    )
    skipped = (
        str(data.learning_history.skipped_transformations)
        if data.learning_history.skipped_transformations
        else "[]"
    )
    last_scan = data.learning_history.last_scan or "never"

    return f"""# Claro Steering File

## Primary Disability
- Type: {data.primary_disability.type}
- Severity: {data.primary_disability.severity}

## Preferences
- Font: {data.preferences.font}
- Size: {data.preferences.size}
- Spacing: {data.preferences.spacing}
- Max Sentence Length: {data.preferences.sentence_length}
- Highlights: {highlights_str}

## Learning History
- Documents Scanned: {data.learning_history.documents_scanned}
- Last Scan: {last_scan}
- Avg Score Improvement: {data.learning_history.avg_score_improvement}
- Preferred Transformations: {preferred}
- Skipped Transformations: {skipped}

## Session Context
- Common Doc Type: {data.session_context.common_doc_type}
- Subject: {data.session_context.subject}
- Avg Length: {data.session_context.avg_length}
- Output Format: {data.session_context.output_format}

## Accumulated Intelligence
- Total Documents: {data.accumulated_intelligence.total_documents}
- Subject Distribution: {data.accumulated_intelligence.subject_distribution}
- Avg Document Readability: {data.accumulated_intelligence.avg_document_readability}
- Avg Score Before: {data.accumulated_intelligence.avg_score_before}
- Avg Score After: {data.accumulated_intelligence.avg_score_after}
- Most Effective Profile: {data.accumulated_intelligence.most_effective_profile}
- Most Common Issues: {data.accumulated_intelligence.most_common_issues}
- Estimated User Level: {data.accumulated_intelligence.estimated_user_level}
- Transformation Success Rate: {data.accumulated_intelligence.transformation_success_rate}%
- Profile Scores: {data.accumulated_intelligence.profile_scores}
"""


def _parse_list_field(value: str) -> list[str]:
    """Parse a list field like \"['a', 'b']\" or \"[]\" into a Python list."""
    value = value.strip()
    if value == "[]" or not value:
        return []
    # Remove surrounding brackets
    inner = value.strip("[]")
    # Split by comma and strip quotes/whitespace
    items = []
    for item in inner.split(","):
        cleaned = item.strip().strip("'\"")
        if cleaned:
            items.append(cleaned)
    return items


def _parse_steering_markdown(content: str) -> SteeringData:
    """Parse steering file markdown content into a SteeringData object.

    Extracts values after the '- Key: ' pattern line by line.
    Falls back to defaults for any missing or unparseable fields.
    """
    defaults = _default_steering_data()

    # Build a key-value map from the markdown
    kv: dict[str, str] = {}
    for line in content.split("\n"):
        line = line.strip()
        if line.startswith("- ") and ": " in line:
            # Remove the leading "- " and split on first ": "
            pair = line[2:]
            key, _, value = pair.partition(": ")
            kv[key.strip().lower()] = value.strip()

    try:
        primary_disability = PrimaryDisability(
            type=kv.get("type", defaults.primary_disability.type),
            severity=kv.get("severity", defaults.primary_disability.severity),
        )

        highlights_raw = kv.get("highlights", "true").lower()
        highlights = highlights_raw == "true"

        preferences = Preferences(
            font=kv.get("font", defaults.preferences.font),
            size=kv.get("size", defaults.preferences.size),
            spacing=kv.get("spacing", defaults.preferences.spacing),
            sentence_length=kv.get(
                "max sentence length", defaults.preferences.sentence_length
            ),
            highlights=highlights,
        )

        docs_scanned_raw = kv.get("documents scanned", "0")
        try:
            documents_scanned = int(docs_scanned_raw)
        except ValueError:
            documents_scanned = 0

        avg_improvement_raw = kv.get("avg score improvement", "0")
        try:
            avg_score_improvement = float(avg_improvement_raw)
        except ValueError:
            avg_score_improvement = 0.0

        learning_history = LearningHistory(
            documents_scanned=documents_scanned,
            last_scan=kv.get("last scan", "never"),
            avg_score_improvement=avg_score_improvement,
            preferred_transformations=_parse_list_field(
                kv.get("preferred transformations", "[]")
            ),
            skipped_transformations=_parse_list_field(
                kv.get("skipped transformations", "[]")
            ),
        )

        session_context = SessionContext(
            common_doc_type=kv.get(
                "common doc type", defaults.session_context.common_doc_type
            ),
            subject=kv.get("subject", defaults.session_context.subject),
            avg_length=kv.get("avg length", defaults.session_context.avg_length),
            output_format=kv.get(
                "output format", defaults.session_context.output_format
            ),
        )

        # Parse accumulated intelligence
        import ast
        total_docs_raw = kv.get("total documents", "0")
        try:
            total_docs_val = int(total_docs_raw)
        except ValueError:
            total_docs_val = 0

        subject_dist_raw = kv.get("subject distribution", "{}")
        try:
            subject_dist_val = ast.literal_eval(subject_dist_raw) if subject_dist_raw != "{}" else {}
        except Exception:
            subject_dist_val = {}

        avg_readability_raw = kv.get("avg document readability", "0")
        try:
            avg_readability_val = float(avg_readability_raw)
        except ValueError:
            avg_readability_val = 0

        avg_before_raw = kv.get("avg score before", "0")
        try:
            avg_before_val = float(avg_before_raw)
        except ValueError:
            avg_before_val = 0

        avg_after_raw = kv.get("avg score after", "0")
        try:
            avg_after_val = float(avg_after_raw)
        except ValueError:
            avg_after_val = 0

        most_effective_raw = kv.get("most effective profile", "none")
        common_issues_raw = kv.get("most common issues", "[]")
        try:
            common_issues_val = _parse_list_field(common_issues_raw)
        except Exception:
            common_issues_val = []

        user_level_raw = kv.get("estimated user level", "unknown")

        success_rate_raw = kv.get("transformation success rate", "0%").replace("%", "")
        try:
            success_rate_val = float(success_rate_raw)
        except ValueError:
            success_rate_val = 0

        profile_scores_raw = kv.get("profile scores", "{}")
        try:
            profile_scores_val = ast.literal_eval(profile_scores_raw) if profile_scores_raw != "{}" else {}
        except Exception:
            profile_scores_val = {}

        accumulated = AccumulatedIntelligence(
            total_documents=total_docs_val,
            subject_distribution=subject_dist_val,
            avg_document_readability=avg_readability_val,
            avg_score_before=avg_before_val,
            avg_score_after=avg_after_val,
            most_effective_profile=most_effective_raw,
            most_common_issues=common_issues_val,
            estimated_user_level=user_level_raw,
            transformation_success_rate=success_rate_val,
            profile_scores=profile_scores_val,
        )

        return SteeringData(
            primary_disability=primary_disability,
            preferences=preferences,
            learning_history=learning_history,
            session_context=session_context,
            accumulated_intelligence=accumulated,
        )
    except Exception:
        # Parse error → reset to defaults
        return defaults


def _generate_trace(action: str, start: float, trace: list[TraceEntry]) -> None:
    """Append a trace entry with agent='profile'."""
    elapsed = time.time() - start
    trace.append(
        TraceEntry(
            agent="profile",
            action=action,
            timestamp=datetime.now(timezone.utc).isoformat(),
            elapsed=f"{elapsed:.1f}s",
        )
    )


def read_steering() -> SteeringData:
    """Read and parse the steering file into structured data.

    If the file does not exist, creates it with default values.
    If the file cannot be parsed, resets to defaults.
    """
    path = STEERING_FILE_PATH

    if not path.exists():
        # Auto-create with defaults
        defaults = _default_steering_data()
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(_steering_to_markdown(defaults), encoding="utf-8")
        except OSError:
            pass  # Best-effort creation; return defaults regardless
        return defaults

    try:
        content = path.read_text(encoding="utf-8")
    except OSError:
        # Read error → return defaults
        return _default_steering_data()

    return _parse_steering_markdown(content)


def update_steering(
    scan_result: dict, profile: str
) -> tuple[list[TraceEntry], SteeringData]:
    """Update steering file with new scan data and profile preferences.

    Args:
        scan_result: Dict with keys:
            - 'overall_score': diagnosis score (before)
            - 'score_after': transformation score (after), defaults to overall_score
            - 'transformations_applied': list of transformation descriptions
            - 'document_title': title of the scanned document
        profile: One of 'dyslexia', 'low_vision', 'cognitive_adhd', 'screen_reader'.

    Returns:
        A tuple of (trace entries, updated SteeringData).
    """
    start = time.time()
    trace: list[TraceEntry] = []

    _generate_trace("Reading current steering file", start, trace)
    data = read_steering()

    # --- Only increment document count for NEW documents (not profile switches) ---
    doc_id = scan_result.get("document_id", scan_result.get("document_title", ""))
    doc_title = scan_result.get("document_title", "")
    cache_key = f"{doc_id}:{profile}"
    is_new_document = doc_id != _last_processed_title.get("doc_id", "")
    is_new_profile_for_doc = cache_key not in _last_processed_title.get("seen", set())

    _last_processed_title["doc_id"] = doc_id
    _last_processed_title["title"] = doc_title
    if "seen" not in _last_processed_title:
        _last_processed_title["seen"] = set()
    _last_processed_title["seen"].add(cache_key)

    new_scanned = data.learning_history.documents_scanned + (1 if is_new_document else 0)

    # --- Update last_scan to current ISO-8601 timestamp ---
    new_last_scan = datetime.now(timezone.utc).isoformat()

    # --- Calculate running average score improvement ---
    score_before = scan_result.get("overall_score", 0)
    score_after = scan_result.get("score_after", score_before)
    improvement = score_after - score_before

    old_avg = data.learning_history.avg_score_improvement
    old_count = data.learning_history.documents_scanned
    if old_count > 0:
        new_avg = round(
            ((old_avg * old_count) + improvement) / new_scanned, 1
        )
    else:
        new_avg = round(float(improvement), 1)

    _generate_trace(
        f"documents_scanned: {old_count} → {new_scanned}, improvement: +{improvement}pts",
        start,
        trace,
    )

    # --- Update preferred_transformations from scan_result ---
    existing_transforms = list(data.learning_history.preferred_transformations)
    new_transforms = scan_result.get("transformations_applied", [])
    for t in new_transforms:
        if t not in existing_transforms:
            existing_transforms.append(t)

    learning_history = LearningHistory(
        documents_scanned=new_scanned,
        last_scan=new_last_scan,
        avg_score_improvement=new_avg,
        preferred_transformations=existing_transforms,
        skipped_transformations=list(data.learning_history.skipped_transformations),
    )

    # --- Update session context from document title ---
    doc_title = scan_result.get("document_title", "")
    session_context = data.session_context
    if doc_title:
        # Infer subject from title — specific patterns first
        title_lower = doc_title.lower()
        if any(w in title_lower for w in ["philosophy", "ethics", "ethical", "ross", "moral", "morality", "metaphysics", "epistemology", "virtue", "deontolog", "utilitarian", "kant", "plato", "aristotle", "socrates", "justice", "right action", "duty", "obligation", "categorical imperative"]):
            subject = "philosophy"
        elif any(w in title_lower for w in ["chem", "molecular", "orbital", "bond", "reaction", "atom", "element"]):
            subject = "chemistry"
        elif any(w in title_lower for w in ["hist", "revolution", "war", "civil", "colonial", "empire", "century", "medieval"]):
            subject = "history"
        elif any(w in title_lower for w in ["psych", "cognitive", "behavior", "mental", "consciousness", "perception"]):
            subject = "psychology"
        elif any(w in title_lower for w in ["bio", "cell", "gene", "evolution", "organism", "ecology", "species"]):
            subject = "biology"
        elif any(w in title_lower for w in ["phys", "quantum", "relativity", "mechanics", "thermodynamics", "energy", "force"]):
            subject = "physics"
        elif any(w in title_lower for w in ["math", "calculus", "algebra", "theorem", "proof", "equation", "integral"]):
            subject = "mathematics"
        elif any(w in title_lower for w in ["comp", "algorithm", "programming", "software", "data structure", "code"]):
            subject = "computer science"
        elif any(w in title_lower for w in ["econ", "market", "supply", "demand", "fiscal", "gdp", "inflation"]):
            subject = "economics"
        elif any(w in title_lower for w in ["lit", "novel", "poetry", "shakespeare", "narrative", "fiction"]):
            subject = "literature"
        elif any(w in title_lower for w in ["politic", "government", "democracy", "constitution", "policy"]):
            subject = "political science"
        elif any(w in title_lower for w in ["sociol", "society", "culture", "class", "inequality"]):
            subject = "sociology"
        else:
            # Default to "misc" — don't grab random words from the title
            subject = "misc"

        # Infer doc type from title
        if any(w in title_lower for w in ["lecture", "lect"]):
            doc_type = "lecture notes"
        elif any(w in title_lower for w in ["syllabus"]):
            doc_type = "syllabus"
        elif any(w in title_lower for w in ["supplemental", "reading", "chapter"]):
            doc_type = "supplemental reading"
        elif any(w in title_lower for w in ["lab", "experiment"]):
            doc_type = "lab report"
        else:
            doc_type = data.session_context.common_doc_type

        # Infer avg length
        word_count = scan_result.get("word_count", 0)
        if word_count > 3000:
            avg_length = "long"
        elif word_count > 1000:
            avg_length = "medium"
        else:
            avg_length = "short"

        session_context = SessionContext(
            common_doc_type=doc_type,
            subject=subject,
            avg_length=avg_length,
            output_format=data.session_context.output_format,
        )

    # --- Update preferences based on profile ---
    profile_prefs = PROFILE_PREFERENCES.get(profile)
    if profile_prefs:
        preferences = Preferences(
            font=profile_prefs["font"],
            size=profile_prefs["size"],
            spacing=profile_prefs["spacing"],
            sentence_length=profile_prefs["sentence_length"],
            highlights=profile_prefs["highlights"],
        )
        _generate_trace(
            f"avg_score_improvement: {old_avg} → {new_avg}", start, trace
        )
        primary_disability = PrimaryDisability(
            type=profile, severity=data.primary_disability.severity
        )
    else:
        preferences = data.preferences
        primary_disability = data.primary_disability

    # --- Accumulate intelligence across all scans ---
    ai = data.accumulated_intelligence
    new_total = ai.total_documents + (1 if is_new_document else 0)

    # Update subject distribution — only for new documents
    subject_dist = dict(ai.subject_distribution)
    if is_new_document:
        doc_subject = session_context.subject if session_context.subject != "general" else "other"
        subject_dist[doc_subject] = subject_dist.get(doc_subject, 0) + 1

    # Rolling averages — only update for new documents
    score_before = scan_result.get("overall_score", 0)
    score_after = scan_result.get("score_after", score_before)
    readability = scan_result.get("avg_sentence_length", 0)

    if is_new_document and new_total > 0:
        new_avg_readability = ((ai.avg_document_readability * ai.total_documents) + readability) / new_total
        new_avg_before = ((ai.avg_score_before * ai.total_documents) + score_before) / new_total
        new_avg_after = ((ai.avg_score_after * ai.total_documents) + score_after) / new_total
    else:
        new_avg_readability = ai.avg_document_readability
        new_avg_before = ai.avg_score_before
        # Always update avg_after since profile switches produce different scores
        new_avg_after = ai.avg_score_after

    # Track profile effectiveness — only for new profile+document combinations
    profile_scores = dict(ai.profile_scores)
    improvement = score_after - score_before
    if is_new_profile_for_doc:
        if profile not in profile_scores:
            profile_scores[profile] = []
        profile_scores[profile].append(improvement)

    # Determine most effective profile
    best_profile = "none"
    best_avg = 0
    for p, scores in profile_scores.items():
        avg = sum(scores) / len(scores) if scores else 0
        if avg > best_avg:
            best_avg = avg
            best_profile = p

    # Track most common issues — only for new documents
    if is_new_document:
        issue_counts = {}
        existing_issues = list(ai.most_common_issues)
        for iss in existing_issues:
            issue_counts[iss] = issue_counts.get(iss, 0) + 1
        new_issues = scan_result.get("issues", [])
        if isinstance(new_issues, list):
            for iss in new_issues:
                name = iss.get("type", iss) if isinstance(iss, dict) else str(iss)
                issue_counts[name] = issue_counts.get(name, 0) + 1
        sorted_issues = sorted(issue_counts.keys(), key=lambda k: issue_counts[k], reverse=True)[:5]
    else:
        sorted_issues = list(ai.most_common_issues)

    # Estimate user level from readability
    if new_avg_readability > 35:
        user_level = "graduate"
    elif new_avg_readability > 25:
        user_level = "upper undergraduate"
    elif new_avg_readability > 15:
        user_level = "undergraduate"
    elif new_avg_readability > 0:
        user_level = "introductory"
    else:
        user_level = "unknown"

    # Success rate
    success_rate = round((new_avg_after / 100) * 100, 1) if new_avg_after > 0 else 0

    accumulated = AccumulatedIntelligence(
        total_documents=new_total,
        subject_distribution=subject_dist,
        avg_document_readability=round(new_avg_readability, 1),
        avg_score_before=round(new_avg_before, 1),
        avg_score_after=round(new_avg_after, 1),
        most_effective_profile=best_profile,
        most_common_issues=sorted_issues,
        estimated_user_level=user_level,
        transformation_success_rate=success_rate,
        profile_scores=profile_scores,
    )

    updated = SteeringData(
        primary_disability=primary_disability,
        preferences=preferences,
        learning_history=learning_history,
        session_context=session_context,
        accumulated_intelligence=accumulated,
    )

    # --- Write back to file ---
    _generate_trace("Writing updated steering file", start, trace)
    try:
        STEERING_FILE_PATH.parent.mkdir(parents=True, exist_ok=True)
        STEERING_FILE_PATH.write_text(
            _steering_to_markdown(updated), encoding="utf-8"
        )
    except OSError as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to write steering file: {exc}",
        )

    _generate_trace("Steering file updated successfully", start, trace)
    return trace, updated


def write_steering(content: str) -> None:
    """Write raw markdown content to the steering file.

    Raises HTTPException 500 on write failure.
    """
    try:
        STEERING_FILE_PATH.parent.mkdir(parents=True, exist_ok=True)
        STEERING_FILE_PATH.write_text(content, encoding="utf-8")
    except OSError as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to write steering file: {exc}",
        )


def get_steering_raw() -> str:
    """Read and return the raw markdown content of the steering file.

    If the file does not exist, creates it with defaults and returns that content.
    """
    path = STEERING_FILE_PATH

    if not path.exists():
        defaults = _default_steering_data()
        content = _steering_to_markdown(defaults)
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        except OSError:
            pass
        return content

    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        # Return default content on read error
        return _steering_to_markdown(_default_steering_data())


def reset_steering() -> str:
    """Reset the steering file to default values. Returns the new content."""
    defaults = _default_steering_data()
    content = _steering_to_markdown(defaults)
    try:
        STEERING_FILE_PATH.parent.mkdir(parents=True, exist_ok=True)
        STEERING_FILE_PATH.write_text(content, encoding="utf-8")
    except OSError as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to reset steering file: {exc}",
        )
    return content
