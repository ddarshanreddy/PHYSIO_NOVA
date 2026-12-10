"""HTTP routes for the AI inference service.

Two surfaces, one pipeline:

* **`POST /analyze` (root)** — the contract the backend actually calls
  (`backend/app/api/v1/ai.py`): multipart `frames` + form `exerciseId` /
  `sessionId`, answered with a *flat* `AnalysisResult`, because the backend
  forwards `resp.json()` verbatim inside its own envelope.

* **`/api/v1/ai/*`** — the same pipeline for direct callers and the frontend:
  health, catalog listing, JSON frame analysis, landmark analysis and offline
  segment analysis.

Error mapping follows the backend's expectations: `>=400` becomes its 422
("engine rejected the request"), `>=500` becomes its 503 ("engine unavailable").
So a *bad image* is 422, and *the model will not load* is 503.
"""

from __future__ import annotations

import base64
import binascii
from typing import List, Optional

from fastapi import APIRouter, File, Form, UploadFile
from fastapi.responses import JSONResponse

from core.config import get_settings
from core.logging import get_logger
from inference.engine import AnalysisEngine, EngineError
from schemas.responses import (
    AnalysisResult,
    AnalyzeFrameRequest,
    AnalyzeLandmarksRequest,
    ErrorResponse,
    ExerciseListResponse,
    HealthResponse,
    SessionAnalyzeRequest,
)

log = get_logger("api")


# --- shared decoding -----------------------------------------------------------


def decode_base64_frame(payload: str, max_bytes: int) -> bytes:
    """Decode a base64 (optionally data-URI) frame with a hard size ceiling.

    The ceiling is checked *after* decode but before the frame reaches the pose
    backend, so an oversized upload is rejected as 413 rather than being handed
    to OpenCV.
    """
    text = payload.strip()
    if "," in text[:128] and text.startswith("data:"):
        text = text.split(",", 1)[1]
    try:
        raw = base64.b64decode(text, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValueError("imageBase64 is not valid base64") from exc
    if len(raw) > max_bytes:
        raise OverflowError(
            f"frame is {len(raw)} bytes, limit is {max_bytes} bytes"
        )
    if not raw:
        raise ValueError("frame is empty")
    return raw


async def read_frame_file(upload: UploadFile, max_bytes: int) -> bytes:
    """Read one multipart file, refusing anything over the image cap."""
    data = await upload.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise OverflowError(f"frame is larger than the {max_bytes} byte limit")
    if not data:
        raise ValueError(f"frame {upload.filename or '<unnamed>'!r} is empty")
    return data


def _error(status: int, detail: str, code: str) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content=ErrorResponse(detail=detail, code=code).model_dump(),
    )


def build_router(engine: AnalysisEngine) -> APIRouter:
    """Build the route table around a concrete engine instance."""
    router = APIRouter()
    settings = get_settings()

    # --- backend-compatible surface (root paths) -----------------------------

    @router.get("/health", response_model=HealthResponse, tags=["health"])
    def get_health() -> HealthResponse:
        """Health probe for the backend's `_engine_health()`.

        Called on `AI_ENGINE_URL` (default `http://localhost:8010`) with a 2 s
        timeout; HTTP 200 means "reachable", then the backend maps this body
        onto its own `{ status, modelVersion }` contract.
        """
        return engine.health()

    @router.post("/analyze", response_model=AnalysisResult, tags=["ai"])
    async def analyze(
        exerciseId: str = Form(...),
        sessionId: Optional[str] = Form(None),
        exerciseKey: Optional[str] = Form(
            None,
            description="Optional stable catalog key. The backend sends only "
                        "exerciseId; direct callers may send this instead so a "
                        "test or script does not depend on id_map.json.",
        ),
        frame: Optional[UploadFile] = File(None),
        frames: Optional[List[UploadFile]] = File(None),
    ) -> AnalysisResult | JSONResponse:
        uploads: List[UploadFile] = []
        if frame is not None:
            uploads.append(frame)
        if frames:
            uploads.extend(frames)
        if not uploads:
            return _error(422, "Provide 'frame' or 'frames'", "no_frames")
        if len(uploads) > settings.MAX_FRAMES_PER_REQUEST:
            return _error(
                422,
                f"At most {settings.MAX_FRAMES_PER_REQUEST} frames per request",
                "too_many_frames",
            )

        payload: List[bytes] = []
        for upload in uploads:
            try:
                payload.append(await read_frame_file(upload, settings.MAX_FRAME_BYTES))
            except OverflowError as exc:
                return _error(413, str(exc), "frame_too_large")
            except ValueError as exc:
                return _error(422, str(exc), "empty_frame")

        try:
            return engine.analyze_encoded(
                payload,
                exercise_id=exerciseId,
                exercise_key=exerciseKey,
                session_id=sessionId,
            )
        except ValueError as exc:
            return _error(422, str(exc), "frame_undecodable")
        except EngineError as exc:
            return _error(422, str(exc), "invalid_request")

    # --- direct-caller surface ------------------------------------------------

    @router.get("/api/v1/ai/health", response_model=HealthResponse, tags=["health"])
    def api_health() -> HealthResponse:
        return engine.health()

    @router.get("/api/v1/ai/exercises", response_model=ExerciseListResponse, tags=["ai"])
    def list_exercises() -> ExerciseListResponse:
        return engine.exercise_list()

    @router.get("/api/v1/ai/model-info", tags=["ai"])
    def get_model_info() -> dict:
        return engine.model_info()

    @router.post("/api/v1/ai/analyze-frame", response_model=AnalysisResult, tags=["ai"])
    def analyze_frame(request: AnalyzeFrameRequest) -> AnalysisResult | JSONResponse:
        try:
            data = decode_base64_frame(request.imageBase64, settings.MAX_FRAME_BYTES)
        except OverflowError as exc:
            return _error(413, str(exc), "frame_too_large")
        except ValueError as exc:
            return _error(422, str(exc), "frame_undecodable")

        try:
            return engine.analyze_encoded(
                [data],
                exercise_id=request.exerciseId,
                exercise_key=request.exerciseKey,
                session_id=request.sessionId,
                timestamps_ms=[request.timestampMs],
            )
        except ValueError as exc:
            return _error(422, str(exc), "frame_undecodable")
        except EngineError as exc:
            return _error(422, str(exc), "invalid_request")

    @router.post(
        "/api/v1/ai/analyze-landmarks", response_model=AnalysisResult, tags=["ai"]
    )
    def analyze_landmarks(request: AnalyzeLandmarksRequest) -> AnalysisResult:
        return engine.analyze_landmarks(
            request.landmarks,
            exercise_id=request.exerciseId,
            exercise_key=request.exerciseKey,
            session_id=request.sessionId,
            timestamp_ms=request.timestampMs,
            frame_index=request.frameIndex,
            maintain_state=request.maintainState,
        )

    @router.post("/api/v1/ai/session/analyze", response_model=AnalysisResult, tags=["ai"])
    def analyze_session(
        request: SessionAnalyzeRequest,
    ) -> AnalysisResult | JSONResponse:
        if len(request.frames) > settings.MAX_FRAMES_PER_REQUEST:
            return _error(
                422,
                f"At most {settings.MAX_FRAMES_PER_REQUEST} frames per request",
                "too_many_frames",
            )

        payload: List[bytes] = []
        timestamps: List[Optional[int]] = []
        for item in request.frames:
            try:
                payload.append(
                    decode_base64_frame(item.imageBase64, settings.MAX_FRAME_BYTES)
                )
            except OverflowError as exc:
                return _error(413, str(exc), "frame_too_large")
            except ValueError as exc:
                return _error(422, str(exc), "frame_undecodable")
            timestamps.append(item.timestampMs)

        try:
            return engine.analyze_encoded(
                payload,
                exercise_id=request.exerciseId,
                exercise_key=request.exerciseKey,
                session_id=request.sessionId,
                timestamps_ms=timestamps,
            )
        except ValueError as exc:
            return _error(422, str(exc), "frame_undecodable")
        except EngineError as exc:
            return _error(422, str(exc), "invalid_request")

    return router
