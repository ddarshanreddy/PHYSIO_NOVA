"""Analytics endpoints — /api/v1/analytics (contract section 9)."""

from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, Query

from app.core.dependencies import CurrentUser, DbSession
from app.core.exceptions import NotFoundError, ValidationAppError
from app.core.permissions import ensure_can_access_patient
from app.models import User
from app.schemas.common import ok, resource
from app.services import analytics_service

router = APIRouter(prefix="/analytics", tags=["analytics"])


def _uuid(value: str, what: str) -> uuid.UUID:
    try:
        return uuid.UUID(value)
    except (ValueError, TypeError):
        raise NotFoundError(f"Invalid {what} id")


async def _accessible_patient(db, user, pid: uuid.UUID) -> None:
    """404 for unknown patients, 403 for unauthorized access (contract order)."""
    patient = await db.get(User, pid)
    if patient is None or patient.role != "patient":
        raise NotFoundError("Patient not found")
    await ensure_can_access_patient(db, user, pid)  # 403 when not assigned


def _parse_day(value: str, name: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValidationAppError(f"Invalid {name} — expected YYYY-MM-DD")


def _parse_month(value: str) -> tuple[date, date]:
    try:
        first = datetime.strptime(value, "%Y-%m").date()
    except ValueError:
        raise ValidationAppError("Invalid month — expected YYYY-MM")
    if first.month == 12:
        nxt = date(first.year + 1, 1, 1)
    else:
        nxt = date(first.year, first.month + 1, 1)
    return first, nxt


@router.get("/patients/{patient_id}")
async def patient_analytics(patient_id: str, user: CurrentUser, db: DbSession):
    pid = _uuid(patient_id, "patient")
    await _accessible_patient(db, user, pid)
    analytics = await analytics_service.patient_analytics(db, pid)
    return resource("analytics", analytics)


@router.get("/patients/{patient_id}/daily")
async def daily_analytics(
    patient_id: str,
    user: CurrentUser,
    db: DbSession,
    date: str = Query(..., description="YYYY-MM-DD"),
):
    pid = _uuid(patient_id, "patient")
    await _accessible_patient(db, user, pid)
    day = _parse_day(date, "date")
    start = datetime(day.year, day.month, day.day, tzinfo=timezone.utc)
    end = start + timedelta(days=1)
    analytics = await analytics_service.patient_analytics(
        db, pid, start=start, end=end
    )
    return resource("analytics", analytics)


@router.get("/patients/{patient_id}/weekly")
async def weekly_analytics(
    patient_id: str,
    user: CurrentUser,
    db: DbSession,
    week_start: str = Query(..., description="YYYY-MM-DD (week start)"),
):
    pid = _uuid(patient_id, "patient")
    await _accessible_patient(db, user, pid)
    start_day = _parse_day(week_start, "week_start")
    start = datetime(start_day.year, start_day.month, start_day.day, tzinfo=timezone.utc)
    analytics = await analytics_service.patient_analytics(
        db, pid, start=start, end=start + timedelta(days=7)
    )
    return resource("analytics", analytics)


@router.get("/patients/{patient_id}/monthly")
async def monthly_analytics(
    patient_id: str,
    user: CurrentUser,
    db: DbSession,
    month: str = Query(..., description="YYYY-MM"),
):
    pid = _uuid(patient_id, "patient")
    await _accessible_patient(db, user, pid)
    first, nxt = _parse_month(month)
    analytics = await analytics_service.patient_analytics(
        db,
        pid,
        start=datetime(first.year, first.month, first.day, tzinfo=timezone.utc),
        end=datetime(nxt.year, nxt.month, nxt.day, tzinfo=timezone.utc),
    )
    return resource("analytics", analytics)
