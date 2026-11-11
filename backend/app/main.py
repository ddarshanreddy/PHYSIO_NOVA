"""PHYSIO_NOVA FastAPI application entrypoint.

Run: python -m uvicorn app.main:app --reload --port 8000 (from backend/)
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from starlette.responses import JSONResponse

from app.api.v1.router import api_router
from app.api.v1.ws import router as ws_router
from app.core.config import settings
from app.core.exceptions import AppError

UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Engine is created lazily — startup never crashes on a missing database.
    yield
    from app.database.connection import dispose_engine

    await dispose_engine()


app = FastAPI(
    title="PHYSIO_NOVA API",
    description="Secure rehabilitation platform API (FastAPI + PostgreSQL).",
    version=settings.VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

# CORS — explicit origin list (never '*') so credentials/cookies work.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition"],
)


@app.middleware("http")
async def origin_check(request: Request, call_next):
    """CSRF defense-in-depth: reject unsafe cross-origin browser requests.

    Browsers always attach Origin to cross-site POST/PUT/PATCH/DELETE; tools
    (curl, tests) send no Origin and are unaffected. SameSite=Lax cookies
    remain the primary CSRF control.
    """
    if request.method in UNSAFE_METHODS:
        origin = request.headers.get("origin")
        if origin and origin not in settings.allowed_origins:
            return JSONResponse(
                {"detail": "Origin not allowed"}, status_code=403
            )
    return await call_next(request)


@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError):
    headers = {}
    if exc.status_code == 401:
        headers["WWW-Authenticate"] = "Bearer"
    return JSONResponse(exc.to_payload(), status_code=exc.status_code, headers=headers)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    # FastAPI default {"detail": [...]} — matches frontend error parsing.
    return JSONResponse({"detail": exc.errors()}, status_code=422)


@app.get("/health", tags=["health"])
async def health():
    """Liveness probe — shape asserted by backend/tests/test_health.py."""
    return {"status": "healthy", "service": "backend"}


app.include_router(api_router, prefix=settings.API_V1_STR)
# WebSocket lives at the root: ws://<host>/ws/rehab/{session_id} (contract 13)
app.include_router(ws_router)
