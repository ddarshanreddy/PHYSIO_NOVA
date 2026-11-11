"""AI inference endpoints — /api/v1/ai (contract section 12).

The actual pose model runs as a separate service (settings.AI_ENGINE_URL).
When it is unreachable the API reports `offline` / returns 503 — it never
fabricates analysis results.
"""

from __future__ import annotations

import time
import uuid

import httpx
from fastapi import APIRouter, File, Form, UploadFile

from app.core.config import settings
from app.core.dependencies import CurrentUser, DbSession
from app.core.exceptions import AppError, ForbiddenError, ValidationAppError
from app.models import AIAnalysisRecord, ExerciseSession
from app.schemas.common import ok, resource
from app.services import storage

router = APIRouter(prefix="/ai", tags=["ai"])

MAX_FRAMES = 10
ENGINE_TIMEOUT_SECONDS = 15.0


def _engine_available() -> bool:
    return bool(settings.AI_ENGINE_URL) and settings.AI_ENGINE_URL != "disabled"


async def _engine_health() -> str:
    """ready | degraded | offline — probed with a short timeout."""
    if not _engine_available():
        return "offline"
    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            resp = await client.get(f"{settings.AI_ENGINE_URL.rstrip('/')}/health")
            if resp.status_code == 200:
                return "ready" if settings.AI_MODEL_VERSION != "unset" else "degraded"
            return "degraded"
    except (httpx.HTTPError, OSError):
        return "offline"


@router.get("/health")
async def ai_health(user: CurrentUser):
    status = await _engine_health()
    return ok({"status": status, "modelVersion": settings.AI_MODEL_VERSION})


@router.post("/analyze")
async def analyze(
    user: CurrentUser,
    db: DbSession,
    sessionId: str | None = Form(None),
    exerciseId: str = Form(...),
    frame: UploadFile | None = File(None),
    frames: list[UploadFile] | None = File(None),
):
    """Server-side posture analysis of one or more frames (multipart).

    patient/doctor only. Validates input first (413/422), then requires the
    engine — 503 when it is unavailable (contract: never invent results).
    """
    if user.role not in ("patient", "doctor"):
        raise ForbiddenError("Analysis is available to patients and doctors only")

    try:
        ex_id = uuid.UUID(exerciseId)
    except (ValueError, TypeError):
        raise ValidationAppError("exerciseId must be a UUID")

    sess = None
    if sessionId:
        try:
            sess_id = uuid.UUID(sessionId)
        except (ValueError, TypeError):
            raise ValidationAppError("sessionId must be a UUID")
        sess = await db.get(ExerciseSession, sess_id)
        if sess is None:
            raise ValidationAppError("sessionId does not match a known session")
        if user.role == "patient" and sess.patient_id != user.id:
            raise ForbiddenError("Not your session")
        if user.role == "doctor":
            from sqlalchemy import select as _select

            from app.models import DoctorPatientAssignment

            row = await db.scalar(
                _select(DoctorPatientAssignment.id).where(
                    DoctorPatientAssignment.doctor_id == user.id,
                    DoctorPatientAssignment.patient_id == sess.patient_id,
                    DoctorPatientAssignment.is_active.is_(True),
                )
            )
            if row is None:
                raise ForbiddenError("Not your patient's session")

    files: list[UploadFile] = []
    if frame is not None:
        files.append(frame)
    if frames:
        files.extend(frames)
    if not files:
        raise ValidationAppError("Provide 'frame' or 'frames'")
    if len(files) > MAX_FRAMES:
        raise ValidationAppError(f"At most {MAX_FRAMES} frames per request")

    validated: list[tuple[str, bytes, str]] = []
    for f in files:
        # read_upload raises 413 when over the image cap; validate enforces type.
        data, client_mime = await storage.read_upload(f, kind="image")
        mime = storage.validate_image(f.filename or "frame.jpg", data, client_mime)
        validated.append((f.filename or "frame.jpg", data, mime))

    payload_frames = [
        {"filename": name, "mime": mime, "base64_size": str(len(data))}
        for name, data, mime in validated
    ]

    if not _engine_available() or await _engine_health() == "offline":
        raise AppError(
            "AI inference engine unavailable", status_code=503, code="ai_offline"
        )

    started = time.perf_counter()
    try:
        async with httpx.AsyncClient(timeout=ENGINE_TIMEOUT_SECONDS) as client:
            files_multipart = [
                ("frames", (name, data, mime)) for name, data, mime in validated
            ]
            data_form = {"exerciseId": exerciseId}
            if sessionId:
                data_form["sessionId"] = sessionId
            resp = await client.post(
                f"{settings.AI_ENGINE_URL.rstrip('/')}/analyze",
                data=data_form,
                files=files_multipart,
            )
    except (httpx.HTTPError, OSError) as exc:
        raise AppError(
            "AI inference engine unavailable", status_code=503, code="ai_offline"
        ) from exc

    if resp.status_code >= 500:
        raise AppError(
            "AI inference engine unavailable", status_code=503, code="ai_offline"
        )
    if resp.status_code >= 400:
        raise ValidationAppError("Engine rejected the analysis request")

    try:
        output = resp.json()
    except ValueError as exc:
        raise AppError(
            "AI inference engine returned an invalid response",
            status_code=503,
            code="ai_offline",
        ) from exc

    duration_ms = int((time.perf_counter() - started) * 1000)

    record = AIAnalysisRecord(
        session_id=sess.id if sess else None,
        patient_id=sess.patient_id if sess else (user.id if user.role == "patient" else None),
        model_version=settings.AI_MODEL_VERSION,
        input_meta={
            "exerciseId": exerciseId,
            "sessionId": sessionId,
            "frameCount": len(files),
            "frames": payload_frames,
        },
        output=output if isinstance(output, dict) else {"result": output},
        duration_ms=duration_ms,
    )
    db.add(record)
    await db.flush()
    return resource(
        "analysis",
        output
        if isinstance(output, dict)
        else {"jointAngles": [], "overallAccuracy": None, "feedback": []},
    )
