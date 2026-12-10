"""FastAPI application factory for the AI inference service.

Run it from the ``ai-engine/`` directory so package-relative imports resolve:

    uvicorn api.app:app --host 127.0.0.1 --port 8010

Port 8010 is the backend's default `AI_ENGINE_URL`; `backend/app/api/v1/ai.py`
probes `GET /health` and posts multipart batches to `POST /analyze`.

The pose model is loaded lazily on the first analysis, not at startup, so the
service can answer `/health` immediately after boot (with `poseModelLoaded:
false`) instead of blocking for model download/initialisation.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncIterator, Optional

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from api.routes import build_router
from core.config import get_settings
from core.logging import configure, get_logger
from inference.engine import AnalysisEngine, EngineError
from pose.landmarker import PoseEstimatorError
from schemas.responses import ErrorResponse

log = get_logger("api")


def create_app(engine: Optional[AnalysisEngine] = None) -> FastAPI:
    """Build the application.

    Pass ``engine`` to inject a stub (tests); otherwise a real engine owning the
    catalog, pose backend and session store is created here.
    """
    settings = get_settings()
    configure(settings.LOG_LEVEL)
    owned = engine is None
    service = engine or AnalysisEngine()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        log.info(
            "Starting %s v%s (model=%s, device=%s, exercises=%d, catalog_error=%s)",
            settings.PROJECT_NAME,
            settings.VERSION,
            settings.MODEL_VERSION,
            settings.INFERENCE_DEVICE,
            len(service.registry),
            service.registry_error or "none",
        )
        yield
        if owned:
            service.close()
        log.info("AI engine stopped")

    app = FastAPI(
        title=settings.PROJECT_NAME,
        version=settings.VERSION,
        description=(
            "Pose-based exercise analysis for PHYSIO_NOVA. Posture verdicts are "
            "three-valued (CORRECT | INCORRECT | UNCERTAIN) and all thresholds "
            "ship as clinically-unvalidated placeholders."
        ),
        lifespan=lifespan,
    )
    app.state.engine = service
    app.include_router(build_router(service))

    @app.exception_handler(PoseEstimatorError)
    async def _pose_unavailable(_: Request, exc: PoseEstimatorError) -> JSONResponse:
        # >=500 so backend/app/api/v1/ai.py maps it to 503 ai_offline rather
        # than pretending the analysis itself was rejected.
        return JSONResponse(
            status_code=503,
            content=ErrorResponse(
                detail=f"Pose model unavailable: {exc}", code="pose_model_unavailable"
            ).model_dump(),
        )

    @app.exception_handler(EngineError)
    async def _engine_error(_: Request, exc: EngineError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content=ErrorResponse(detail=str(exc), code="invalid_request").model_dump(),
        )

    @app.exception_handler(ValueError)
    async def _bad_input(_: Request, exc: ValueError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content=ErrorResponse(detail=str(exc), code="invalid_input").model_dump(),
        )

    @app.exception_handler(Exception)
    async def _unhandled(_: Request, exc: Exception) -> JSONResponse:
        log.exception("Unhandled AI engine error: %s", exc)
        return JSONResponse(
            status_code=500,
            content=ErrorResponse(
                detail=f"Internal AI engine error: {exc}", code="internal_error"
            ).model_dump(),
        )

    if settings.CORS_ORIGINS:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.CORS_ORIGINS,
            allow_credentials=True,
            allow_methods=["GET", "POST", "OPTIONS"],
            allow_headers=["*"],
        )

    return app


app = create_app()
