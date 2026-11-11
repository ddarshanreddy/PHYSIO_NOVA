"""API v1 route aggregation."""

from fastapi import APIRouter

from app.api.v1 import (
    admin,
    ai,
    analytics,
    appointments,
    auth,
    conditions,
    doctors,
    exercises,
    files,
    notifications,
    patients,
    prescriptions,
    reports,
    sessions,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(admin.router)
api_router.include_router(doctors.router)
api_router.include_router(patients.router)
api_router.include_router(conditions.router)
api_router.include_router(exercises.router)
api_router.include_router(prescriptions.router)
api_router.include_router(sessions.router)
api_router.include_router(reports.router)
api_router.include_router(files.router)
api_router.include_router(analytics.router)
api_router.include_router(appointments.router)
api_router.include_router(notifications.router)
api_router.include_router(ai.router)


@api_router.get("/health", tags=["health"])
async def api_health():
    """Service + database reachability (never fails hard)."""
    db_status = "unavailable"
    try:
        from sqlalchemy import text

        from app.database.connection import get_engine

        engine = get_engine()
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception:
        db_status = "unavailable"

    from app.schemas.common import ok

    return ok(
        {
            "status": "healthy",
            "service": "backend",
            "database": db_status,
            "version": "0.1.0",
        }
    )
