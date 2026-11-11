"""Patient context loading: profile + active assignment + recovery milestone."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.models import (
    Condition,
    DoctorPatientAssignment,
    ExerciseSession,
    PatientProfile,
    SessionExercise,
    User,
)

MILESTONE_WINDOW_DAYS = 14


@dataclass
class PatientContext:
    user: User
    profile: PatientProfile | None
    assignment: DoctorPatientAssignment | None
    condition: Condition | None
    doctor: User | None

    @property
    def doctor_id(self) -> uuid.UUID | None:
        return self.assignment.doctor_id if self.assignment else None

    @property
    def condition_id(self) -> uuid.UUID | None:
        return self.assignment.condition_id if self.assignment else None


async def load_patient_context(
    db: AsyncSession, patient_id: uuid.UUID, *, require: bool = True
) -> PatientContext | None:
    user = await db.scalar(
        select(User).where(
            User.id == patient_id,
            User.role == "patient",
            User.deleted_at.is_(None),
        )
    )
    if user is None:
        if require:
            raise NotFoundError("Patient not found")
        return None

    profile = await db.scalar(
        select(PatientProfile).where(PatientProfile.user_id == patient_id)
    )
    assignment = await db.scalar(
        select(DoctorPatientAssignment)
        .where(
            DoctorPatientAssignment.patient_id == patient_id,
            DoctorPatientAssignment.is_active.is_(True),
        )
        .order_by(DoctorPatientAssignment.created_at.desc())
        .limit(1)
    )
    condition = None
    doctor = None
    if assignment and assignment.condition_id:
        condition = await db.scalar(
            select(Condition).where(Condition.id == assignment.condition_id)
        )
    if assignment:
        doctor = await db.scalar(
            select(User).where(User.id == assignment.doctor_id)
        )
    return PatientContext(
        user=user, profile=profile, assignment=assignment, condition=condition, doctor=doctor
    )


async def recovery_milestone(db: AsyncSession, patient_id: uuid.UUID) -> float:
    """Recovery milestone (%) = average target completion of recent sessions.

    Only measured session data is used; returns 0.0 when no sessions exist.
    """
    since = datetime.now(timezone.utc) - timedelta(days=MILESTONE_WINDOW_DAYS)
    rows = (
        await db.scalars(
            select(ExerciseSession)
            .where(
                ExerciseSession.patient_id == patient_id,
                ExerciseSession.status == "completed",
                ExerciseSession.started_at >= since,
            )
            .order_by(ExerciseSession.started_at.desc())
        )
    ).all()
    ratios: list[float] = []
    for s in rows:
        target = s.reps_target
        if target and target > 0:
            ratios.append(min(s.reps_completed / target, 1.0))
        elif s.reps_completed > 0:
            ratios.append(1.0)
    if not ratios:
        return 0.0
    return round(100.0 * sum(ratios) / len(ratios), 1)


async def patient_profile_payload(db: AsyncSession, ctx: PatientContext) -> dict[str, Any]:
    """Full PatientProfile DTO (contract section 2)."""
    from app.schemas.user import patient_payload

    milestone = await recovery_milestone(db, ctx.user.id)
    return patient_payload(
        ctx.user,
        ctx.profile,
        assigned_doctor_id=ctx.doctor_id,
        assigned_doctor_name=ctx.doctor.full_name if ctx.doctor else None,
        assigned_condition_id=ctx.condition_id,
        primary_condition=ctx.condition.name if ctx.condition else None,
        recovery_milestone_percent=milestone,
    )


async def active_session_exists(db: AsyncSession, patient_id: uuid.UUID) -> bool:
    stmt = (
        select(ExerciseSession.id)
        .where(
            ExerciseSession.patient_id == patient_id,
            ExerciseSession.status == "in_progress",
        )
        .limit(1)
    )
    return (await db.scalar(stmt)) is not None
