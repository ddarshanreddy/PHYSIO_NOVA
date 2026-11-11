"""Patient endpoints — /api/v1/patients/* (contract section 5)."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import func, select

from app.core.dependencies import CurrentUser, DbSession, PaginationDep
from app.core.exceptions import ForbiddenError, NotFoundError
from app.models import (
    Condition,
    Exercise,
    Prescription,
    User,
)
from app.schemas.common import ok, resource
from app.schemas.domain import condition_payload, exercise_payload, prescription_payload, user_names
from app.services import analytics_service
from app.services.patient_context import (
    load_patient_context,
    patient_profile_payload,
)

router = APIRouter(prefix="/patients", tags=["patients"])


def _uuid(value: str, what: str) -> uuid.UUID:
    try:
        return uuid.UUID(value)
    except (ValueError, TypeError):
        raise NotFoundError(f"Invalid {what} id")


async def _assert_self_or_staff(user: User, patient_id: uuid.UUID, db) -> None:
    """patients/{id} reads: the patient themselves, an assigned doctor, or admin."""
    from app.core.permissions import ensure_can_access_patient

    await ensure_can_access_patient(db, user, patient_id)


@router.get("/me")
async def patient_me(user: CurrentUser, db: DbSession):
    if user.role != "patient":
        raise ForbiddenError("Patient role required")
    ctx = await load_patient_context(db, user.id)
    return resource("patient", await patient_profile_payload(db, ctx))


@router.get("/conditions")
async def patient_conditions(user: CurrentUser, db: DbSession, page: PaginationDep):
    """Conditions assigned to the patient (via their active assignment)."""
    if user.role != "patient":
        raise ForbiddenError("Patient role required")
    ctx = await load_patient_context(db, user.id)
    conditions = []
    if ctx and ctx.condition:
        conditions = [condition_payload(ctx.condition)]
    elif ctx:
        # No assigned condition: return [] (never auto-prescribe catalog items).
        conditions = []
    return ok(page.envelope(conditions, len(conditions)))


@router.get("/exercises")
async def patient_exercises(user: CurrentUser, db: DbSession, page: PaginationDep):
    """Exercises currently prescribed (active prescriptions only)."""
    if user.role != "patient":
        raise ForbiddenError("Patient role required")
    from app.models import PrescriptionExercise

    stmt = (
        select(Exercise)
        .join(PrescriptionExercise, PrescriptionExercise.exercise_id == Exercise.id)
        .join(Prescription, Prescription.id == PrescriptionExercise.prescription_id)
        .where(
            Prescription.patient_id == user.id,
            Prescription.status == "Active",
            Prescription.deleted_at.is_(None),
            Exercise.deleted_at.is_(None),
        )
        .distinct()
    )
    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = int(await db.scalar(count_stmt) or 0)
    rows = (
        await db.scalars(
            stmt.order_by(Exercise.title).offset(page.offset).limit(page.limit)
        )
    ).all()
    items = [exercise_payload(e) for e in rows]
    return ok(page.envelope(items, total))


@router.get("/prescriptions")
async def patient_prescriptions(user: CurrentUser, db: DbSession, page: PaginationDep):
    """Prescriptions with status (Prescription[])."""
    if user.role != "patient":
        raise ForbiddenError("Patient role required")
    total = int(
        await db.scalar(
            select(func.count())
            .select_from(Prescription)
            .where(
                Prescription.patient_id == user.id,
                Prescription.deleted_at.is_(None),
            )
        )
        or 0
    )
    rows = (
        await db.scalars(
            select(Prescription)
            .where(
                Prescription.patient_id == user.id,
                Prescription.deleted_at.is_(None),
            )
            .order_by(Prescription.created_at.desc())
            .offset(page.offset)
            .limit(page.limit)
        )
    ).all()
    names = await user_names(db, [r.patient_id for r in rows] + [r.doctor_id for r in rows])
    cond_ids = {r.condition_id for r in rows if r.condition_id}
    cond_names: dict[uuid.UUID, str] = {}
    if cond_ids:
        crows = (
            await db.execute(select(Condition.id, Condition.name).where(Condition.id.in_(cond_ids)))
        ).all()
        cond_names = {r[0]: r[1] for r in crows}
    items = [
        prescription_payload(
            r,
            patient_name=names.get(r.patient_id),
            doctor_name=names.get(r.doctor_id),
            condition_name=cond_names.get(r.condition_id),
        )
        for r in rows
    ]
    return ok(page.envelope(items, total))


@router.get("/dashboard")
async def patient_dashboard(user: CurrentUser, db: DbSession):
    """Patient KPIs + weekly progress (PatientAnalytics shape)."""
    if user.role != "patient":
        raise ForbiddenError("Patient role required")
    analytics = await analytics_service.patient_analytics(db, user.id)
    return resource("analytics", analytics)


@router.get("/{patient_id}/sessions")
async def patient_sessions(
    patient_id: str,
    user: CurrentUser,
    db: DbSession,
    page: PaginationDep,
):
    """Session history — owner, assigned doctor or admin (contract section 7)."""
    pid = _uuid(patient_id, "patient")
    await _assert_self_or_staff(user, pid, db)

    from app.models import ExerciseSession

    total = int(
        await db.scalar(
            select(func.count())
            .select_from(ExerciseSession)
            .where(ExerciseSession.patient_id == pid)
        )
        or 0
    )
    rows = (
        await db.scalars(
            select(ExerciseSession)
            .where(ExerciseSession.patient_id == pid)
            .order_by(ExerciseSession.started_at.desc())
            .offset(page.offset)
            .limit(page.limit)
        )
    ).all()
    names = await user_names(db, [pid])
    from app.schemas.domain import session_payload

    items = [session_payload(s, patient_name=names.get(pid)) for s in rows]
    return ok(page.envelope(items, total))


@router.get("/{patient_id}/profile")
async def patient_profile(patient_id: str, user: CurrentUser, db: DbSession):
    """Patient profile read: self, assigned doctor, or admin."""
    pid = _uuid(patient_id, "patient")
    await _assert_self_or_staff(user, pid, db)
    ctx = await load_patient_context(db, pid)
    if ctx is None:
        raise NotFoundError("Patient not found")
    return resource("patient", await patient_profile_payload(db, ctx))
