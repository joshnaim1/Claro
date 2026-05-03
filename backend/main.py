"""FastAPI application for the Claro document accessibility platform.

Configures CORS, registers all route handlers, and wires the four agents
(Ingestion, Diagnosis, Transformation, Profile) together through REST endpoints.
"""

import sys
import traceback
from pathlib import Path

# Ensure the backend directory is on sys.path so that agent submodules
# can import sibling modules (models, bedrock_client, store) directly.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from datetime import datetime, timezone

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from agents.ingestion import ingest
from agents.diagnosis import diagnose
from agents.transformation import transform
from agents.profile import (
    get_steering_raw,
    read_steering,
    reset_steering,
    update_steering,
    write_steering,
)
from models import TraceEntry
from store import store

# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------

app = FastAPI(title="Claro", description="Document accessibility platform")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "*",  # Allow all origins for hackathon flexibility
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Helper: build an error trace entry
# ---------------------------------------------------------------------------

def _error_trace(agent: str, message: str) -> TraceEntry:
    """Create a trace entry for an error condition."""
    return TraceEntry(
        agent=agent,
        action=f"Error: {message}",
        timestamp=datetime.now(timezone.utc).isoformat(),
        elapsed="0.0s",
    )


# ---------------------------------------------------------------------------
# POST /upload — Ingestion Agent
# ---------------------------------------------------------------------------

@app.post("/upload")
async def upload(
    file: UploadFile | None = File(None),
    url: str | None = Form(None),
    text: str | None = Form(None),
):
    """Accept a PDF file, URL, or pasted text and run the Ingestion Agent."""
    try:
        result = await ingest(file, url, text)
    except HTTPException:
        raise
    except Exception as exc:
        traceback.print_exc()
        trace_entry = _error_trace("ingestion", str(exc))
        store.add_trace(trace_entry)
        raise HTTPException(status_code=500, detail=str(exc))

    # Save to store and log traces
    store.save_ingestion(result.document_id, result)
    store.add_traces(result.trace)

    return result


# ---------------------------------------------------------------------------
# POST /diagnose — Diagnosis Agent
# ---------------------------------------------------------------------------

@app.post("/diagnose")
async def diagnose_endpoint(body: dict):
    """Accept a document_id, retrieve content from store, and run the Diagnosis Agent."""
    document_id = body.get("document_id")
    if not document_id:
        trace_entry = _error_trace("diagnosis", "Missing document_id")
        store.add_trace(trace_entry)
        raise HTTPException(
            status_code=400,
            detail="Missing document_id in request body",
        )

    record = store.get_document(document_id)
    if not record or not record.ingestion:
        trace_entry = _error_trace("diagnosis", f"Document {document_id} not found")
        store.add_trace(trace_entry)
        raise HTTPException(
            status_code=404,
            detail=f"Document {document_id} not found in store",
        )

    ingestion_result = record.ingestion

    try:
        result = diagnose(ingestion_result)
    except HTTPException:
        raise
    except Exception as exc:
        traceback.print_exc()
        trace_entry = _error_trace("diagnosis", str(exc))
        store.add_trace(trace_entry)
        raise HTTPException(status_code=500, detail=str(exc))

    # Save to store and log traces
    store.save_diagnosis(document_id, result)
    store.add_traces(result.trace)

    return result


# ---------------------------------------------------------------------------
# POST /transform — Transformation Agent
# ---------------------------------------------------------------------------

@app.post("/transform")
async def transform_endpoint(body: dict):
    """Accept document_id + profile, retrieve ORIGINAL content from store, and transform.

    CRITICAL: Always uses the original ingestion result, never a previous
    transformation's output. This satisfies Requirement 3.7.
    """
    document_id = body.get("document_id")
    profile = body.get("profile")

    if not document_id or not profile:
        trace_entry = _error_trace("transformation", "Missing document_id or profile")
        store.add_trace(trace_entry)
        raise HTTPException(
            status_code=400,
            detail="Missing document_id or profile in request body",
        )

    record = store.get_document(document_id)
    if not record or not record.ingestion:
        trace_entry = _error_trace(
            "transformation", f"Document {document_id} not found"
        )
        store.add_trace(trace_entry)
        raise HTTPException(
            status_code=404,
            detail=f"Document {document_id} not found in store",
        )

    # CRITICAL: Use ORIGINAL ingestion result, not previous transformation output
    ingestion_result = record.ingestion
    diagnosis_result = record.diagnosis

    if not diagnosis_result:
        trace_entry = _error_trace(
            "transformation",
            f"No diagnosis found for document {document_id}. Run /diagnose first.",
        )
        store.add_trace(trace_entry)
        raise HTTPException(
            status_code=400,
            detail=f"No diagnosis found for document {document_id}. Run /diagnose first.",
        )

    try:
        result = transform(ingestion_result, profile, diagnosis_result)
    except HTTPException:
        raise
    except Exception as exc:
        traceback.print_exc()
        trace_entry = _error_trace("transformation", str(exc))
        store.add_trace(trace_entry)
        raise HTTPException(status_code=500, detail=str(exc))

    # Save to store and log traces
    store.save_transformation(document_id, result)
    store.add_traces(result.trace)

    # Update steering file with real transformation data
    try:
        scan_data = {
            "document_id": document_id,
            "overall_score": diagnosis_result.overall_score,
            "score_after": result.accessibility_score_after,
            "transformations_applied": result.transformations_applied,
            "document_title": ingestion_result.title,
            "word_count": ingestion_result.word_count,
            "avg_sentence_length": diagnosis_result.readability.avg_sentence_length,
            "issues": [{"type": i.type} for i in diagnosis_result.issues],
        }
        profile_trace, _ = update_steering(scan_data, profile)
        store.add_traces(profile_trace)
    except Exception:
        pass  # Non-fatal

    return result


# ---------------------------------------------------------------------------
# GET /steering — Read steering file
# ---------------------------------------------------------------------------

@app.get("/steering")
async def get_steering():
    """Return both raw steering file content and parsed SteeringData."""
    raw_content = get_steering_raw()
    parsed = read_steering()

    return {
        "content": raw_content,
        "parsed": parsed.model_dump(),
    }


# ---------------------------------------------------------------------------
# PUT /steering — Write steering file
# ---------------------------------------------------------------------------

@app.put("/steering")
async def put_steering(body: dict):
    """Accept raw markdown content and write it to the steering file."""
    content = body.get("content")
    if content is None:
        raise HTTPException(
            status_code=400,
            detail="Missing 'content' field in request body",
        )

    try:
        write_steering(content)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to write steering file: {exc}",
        )

    return {"success": True, "message": "Steering file updated"}


# ---------------------------------------------------------------------------
# POST /steering/reset — Reset steering file to defaults
# ---------------------------------------------------------------------------

@app.post("/steering/reset")
async def reset_steering_endpoint():
    """Reset the steering file to default values."""
    content = reset_steering()
    return {"success": True, "message": "Steering file reset to defaults", "content": content}


# ---------------------------------------------------------------------------
# POST /upload-and-process — Chain: Ingestion → Diagnosis → Profile update
# ---------------------------------------------------------------------------

@app.post("/upload-and-process")
async def upload_and_process(
    file: UploadFile | None = File(None),
    url: str | None = Form(None),
    text: str | None = Form(None),
    profile: str | None = Form(None),
    demo: str | None = Form(None),
):
    """Chain Ingestion → Diagnosis → Profile Agent update."""
    import time as _time
    _request_start = _time.time()
    merged_trace: list[TraceEntry] = []

    # --- Step 1: Ingestion ---
    if demo and demo.lower() in ("true", "1", "yes", "primary", "secondary", "2"):
        # Try to load demo data if available
        try:
            from demo_data import get_demo_ingestion

            ingestion_result = get_demo_ingestion(demo)
            merged_trace.extend(ingestion_result.trace)
        except ImportError:
            # demo_data module not yet created — fall back to regular ingestion
            try:
                ingestion_result = await ingest(file, url, text)
                merged_trace.extend(ingestion_result.trace)
            except HTTPException:
                raise
            except Exception as exc:
                traceback.print_exc()
                trace_entry = _error_trace("ingestion", str(exc))
                merged_trace.append(trace_entry)
                store.add_traces(merged_trace)
                raise HTTPException(status_code=500, detail=str(exc))
    else:
        try:
            ingestion_result = await ingest(file, url, text)
            merged_trace.extend(ingestion_result.trace)
        except HTTPException:
            raise
        except Exception as exc:
            traceback.print_exc()
            trace_entry = _error_trace("ingestion", str(exc))
            merged_trace.append(trace_entry)
            store.add_traces(merged_trace)
            raise HTTPException(status_code=500, detail=str(exc))

    # Save ingestion result
    store.save_ingestion(ingestion_result.document_id, ingestion_result)

    # --- Step 2: Diagnosis ---
    try:
        diagnosis_result = diagnose(ingestion_result)
        merged_trace.extend(diagnosis_result.trace)
    except HTTPException:
        raise
    except Exception as exc:
        traceback.print_exc()
        trace_entry = _error_trace("diagnosis", str(exc))
        merged_trace.append(trace_entry)
        store.add_traces(merged_trace)
        raise HTTPException(status_code=500, detail=str(exc))

    # Save diagnosis result
    store.save_diagnosis(ingestion_result.document_id, diagnosis_result)

    # --- Step 3: Profile Agent — update session context only (scan count updates after transform) ---
    # Just generate a trace entry for the profile agent activity
    from datetime import datetime as _dt
    profile_trace_entry = TraceEntry(
        agent="profile",
        action=f"Profile set to {profile or 'dyslexia'} — steering updates after transformation",
        timestamp=_dt.now(timezone.utc).isoformat(),
        elapsed="0.1s",
    )
    merged_trace.append(profile_trace_entry)

    # Add all merged traces to the global trace log
    store.add_traces(merged_trace)

    return {
        "ingestion": ingestion_result.model_dump(),
        "diagnosis": diagnosis_result.model_dump(),
        "document_id": ingestion_result.document_id,
        "trace": [t.model_dump() for t in merged_trace],
        "processing_time_seconds": round(_time.time() - _request_start, 1),
    }


# ---------------------------------------------------------------------------
# Uvicorn runner
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
