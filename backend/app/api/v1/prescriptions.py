"""Prescription management — /api/v1/prescriptions (contract addition).

Doctor CRUD; patients read their own; admin may read all.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime, timezone

from fastapi import APIRouter
from pydantic import Field
from sqlalchemy import func, select

from app.core.dependencies import CurrentUser, DbSession, PaginationDep
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError, ValidationAppError
from app.database.base import utcnow
from app.models import (
    Condition,
    DoctorPatientAssignment,
    Exercise,
    Prescription,
    PrescriptionExercise,
    User,
)
from app.schemas.auth import CamelModel
from app.schemas.common import ok, resource
from app.schemas.domain import PRESCRIPTION_STATUSES, prescription_payload, user_names
from app.services.audit import record_audit
from app.services.notification import TYPE_PRESCRIPTION_ASSIGNED, notify

router = APIRouter(prefix="/prescriptions", tags=["prescriptions"])

# Users who may WRITE prescriptions
async def _require_prescriber(user: User) -> User:
    if user.role == "admin":
        return user
    if user.role == "doctor" and user.is_verified:
        return user
    raise ForbiddenError("Verified doctor role required to create prescriptions")


class PrescriptionExerciseIn(CamelModel):
    exercise_id: str
    target_reps: int | None = Field(default=None, ge=1, le=500)
    target_sets: int | None = Field(default=None, ge=1, le=50)
    doctor_notes: str | None = None


class PrescriptionIn(CamelModel):
    patient_id: str
    condition_id: str | None = None
    exercises: list[PrescriptionExerciseIn] = Field(min_length=1)
    frequency_per_week: int = Field(default=3, ge=1, le=7)
    duration_weeks: int = Field(default=4, ge=1, le=52)
    start_date: str | None = None  # YYYY-MM-DD
    end_date: str | None = None
    notes: str | None = None
    status: str = "Active"


class PrescriptionUpdate(CamelModel):
    condition_id: str | None = None
    exercises: list[PrescriptionExerciseIn] | None = None
    frequency_per_week: int | None = Field(default=None, ge=1, le=7)
    duration_weeks: int | None = Field(default=None, ge=1, le=52)
    start_date: str | None = None
    end_date: str | None = None
    notes: str | None = None
    status: str | None = None


def _uuid(value: str, what: str) -> uuid.UUID:
    try:
        return uuid.UUID(value)
    except (ValueError, TypeError):
        raise NotFoundError(f"Invalid {what} id")


def _parse_date(value: str | None, field: str = "date") -> date | None:
    if value is None:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValidationAppError(f"Invalid {field} — expected YYYY-MM-DD")


async def _can_access(db, user: User, rx: Prescription) -> bool:
    if user.role == "admin" or user.id in (rx.patient_id, rx.doctor_id):
        return True
    if user.role == "patient":
        return False
    # Another doctor: only with an active assignment to the patient.
    if user.role == "doctor":
        row = await db.scalar(
            select(DoctorPatientAssignment.id).where(
                DoctorPatientAssignment.doctor_id == user.id,
                DoctorPatientAssignment.patient_id == rx.patient_id,
                DoctorPatientAssignment.is_active.is_(True),
            )
        )
        return row is not None
    return False


async def _full_payload(db, rx: Prescription) -> dict:
    names = await user_names(db, [rx.patient_id, rx.doctor_id])
    cond_name = None
    if rx.condition_id:
        cond_name = await db.scalar(
            select(Condition.name).where(Condition.id == rx.condition_id)
        )
    ex_ids = [pe.exercise_id for pe in rx.exercises]
    ex_names: dict[uuid.UUID, str] = {}
    if ex_ids:
        rows = (
            await db.execute(select(Exercise.id, Exercise.title).where(Exercise.id.in_(ex_ids)))
        ).all()
        ex_names = {r[0]: r[1] for r in rows}
    return prescription_payload(
        rx,
        patient_name=names.get(rx.patient_id),
        doctor_name=names.get(rx.doctor_id),
        condition_name=cond_name,
        exercise_names=ex_names,
    )


@router.post("", status_code=201)
async def create_prescription(
    data: PrescriptionIn, user: CurrentUser, db: DbSession
):
    """Create a prescription — verified doctor, patient must be assigned."""
    actor = await _require_prescriber(user)
    pid = _uuid(data.patient_id, "patient")

    patient = await db.scalar(
        select(User).where(
            User.id == pid, User.role == "patient", User.deleted_at.is_(None)
        )
    )
    if patient is None:
        raise NotFoundError("Patient not found")

    if actor.role == "doctor":
        assigned = await db.scalar(
            select(DoctorPatientAssignment.id).where(
                DoctorPatientAssignment.doctor_id == actor.id,
                DoctorPatientAssignment.patient_id == pid,
                DoctorPatientAssignment.is_active.is_(True),
            )
        )
        if assigned is None:
            raise ForbiddenError(
                "Patient is not assigned to you — create an assignment first"
            )

    if data.status not in PRESCRIPTION_STATUSES:
        raise ValidationAppError(
            f"status must be one of: {', '.join(PRESCRIPTION_STATUSES)}"
        )

    condition_id = None
    if data.condition_id:
        condition_id = _uuid(data.condition_id, "condition")
        cond = await db.scalar(
            select(Condition).where(
                Condition.id == condition_id, Condition.deleted_at.is_(None)
            )
        )
        if cond is None:
            raise NotFoundError("Condition not found")

    items: list[tuple[Exercise, PrescriptionExerciseIn]] = []
    for spec in data.exercises:
        eid = _uuid(spec.exercise_id, "exercise")
        ex = await db.scalar(
            select(Exercise).where(Exercise.id == eid, Exercise.deleted_at.is_(None))
        )
        if ex is None:
            raise NotFoundError(f"Exercise not found: {spec.exercise_id}")
        items.append((ex, spec))

    start = _parse_date(data.start_date) or datetime.now(timezone.utc).date()
    end = _parse_date(data.end_date, "endDate")
    if end and end < start:
        raise ValidationAppError("endDate must be on or after startDate")

    doctor_id = actor.id if actor.role == "doctor" else (
        await _assigned_or_admin_doctor(db, pid)
    )

    rx = Prescription(
        patient_id=pid,
        doctor_id=doctor_id,
        condition_id=condition_id,
        notes=data.notes,
        frequency_per_week=data.frequency_per_week,
        duration_weeks=data.duration_weeks,
        start_date=start,
        end_date=end,
        status=data.status,
    )
    db.add(rx)
    await db.flush()
    for idx, (ex, spec) in enumerate(items):
        db.add(
            PrescriptionExercise(
                prescription_id=rx.id,
                exercise_id=ex.id,
                target_reps=spec.target_reps or ex.target_reps,
                target_sets=spec.target_sets or ex.target_sets,
                order_index=idx,
                doctor_notes=spec.doctor_notes,
            )
        )

    await record_audit(
        db,
        action="prescription_created",
        actor_id=actor.id,
        resource_type="prescription",
        resource_id=str(rx.id),
        details={"patient_id": str(pid), "exercise_count": len(items)},
    )
    await notify(
        db,
        user_id=pid,
        type=TYPE_PRESCRIPTION_ASSIGNED,
        title="New exercise program",
        body=f"{actor.full_name} created a prescription with {len(items)} exercise(s).",
        data={"prescriptionId": str(rx.id)},
    )
    await db.flush()
    await db.refresh(rx)  # populate selectin exercises collection
    payload = await _full_payload(db, rx)
    return resource("prescription", payload)


async def _assigned_or_admin_doctor(db, patient_id: uuid.UUID) -> uuid.UUID:
    doc = await db.scalar(
        select(DoctorPatientAssignment.doctor_id)
        .where(
            DoctorPatientAssignment.patient_id == patient_id,
            DoctorPatientAssignment.is_active.is_(True),
        )
        .order_by(DoctorPatientAssignment.created_at.desc())
        .limit(1)
    )
    if doc:
        return doc
    # Admin-created with no assigned doctor: attribute to a system admin is not
    # allowed — require an assignment instead.
    raise ValidationAppError(
        "Patient has no assigned doctor — assign one before creating a prescription"
    )


@router.get("")
async def list_prescriptions(
    user: CurrentUser, db: DbSession, page: PaginationDep,
    patient_id: str | None = None,
    status: str | None = None,
    doctor_id: str | None = None,
):
    """Paginated prescriptions scoped to the caller's authorization."""
    stmt = select(Prescription).where(Prescription.deleted_at.is_(None))
    count_stmt = (
        select(func.count()).select_from(Prescription).where(
            Prescription.deleted_at.is_(None)
        )
    )

    if user.role == "patient":
        stmt = stmt.where(Prescription.patient_id == user.id)
        count_stmt = count_stmt.where(Prescription.patient_id == user.id)
    elif user.role == "doctor":
        # Own prescriptions + those of assigned patients.
        assigned = select(DoctorPatientAssignment.patient_id).where(
            DoctorPatientAssignment.doctor_id == user.id,
            DoctorPatientAssignment.is_active.is_(True),
        )
        stmt = stmt.where(
            (Prescription.doctor_id == user.id)
            | (Prescription.patient_id.in_(assigned))
        )
        count_stmt = count_stmt.where(
            (Prescription.doctor_id == user.id)
            | (Prescription.patient_id.in_(assigned))
        )
    # admin: no scoping

    if patient_id:
        pid = _uuid(patient_id, "patient")
        stmt = stmt.where(Prescription.patient_id == pid)
        count_stmt = count_stmt.where(Prescription.patient_id == pid)
    if doctor_id:
        did = _uuid(doctor_id, "doctor")
        stmt = stmt.where(Prescription.doctor_id == did)
        count_stmt = count_stmt.where(Prescription.doctor_id == did)
    if status:
        stmt = stmt.where(Prescription.status == status)
        count_stmt = count_stmt.where(Prescription.status == status)

    total = int(await db.scalar(count_stmt) or 0)
    rows = (
        await db.scalars(
            stmt.order_by(Prescription.created_at.desc())
            .offset(page.offset)
            .limit(page.limit)
        )
    ).all()
    names = await user_names(
        db, [r.patient_id for r in rows] + [r.doctor_id for r in rows]
    )
    items = [
        prescription_payload(r, patient_name=names.get(r.patient_id), doctor_name=names.get(r.doctor_id))
        for r in rows
    ]
    return ok(page.envelope(items, total))


@router.get("/{prescription_id}")
async def get_prescription(prescription_id: str, user: CurrentUser, db: DbSession):
    rid = _uuid(prescription_id, "prescription")
    rx = await db.scalar(
        select(Prescription).where(
            Prescription.id == rid, Prescription.deleted_at.is_(None)
        )
    )
    if rx is None:
        raise NotFoundError("Prescription not found")
    if not await _can_access(db, user, rx):
        raise ForbiddenError("Not authorized for this prescription")
    return resource("prescription", await _full_payload(db, rx))


@router.put("/{prescription_id}")
async def update_prescription(
    prescription_id: str, data: PrescriptionUpdate, user: CurrentUser, db: DbSession
):
    rid = _uuid(prescription_id, "prescription")
    rx = await db.scalar(
        select(Prescription).where(
            Prescription.id == rid, Prescription.deleted_at.is_(None)
        )
    )
    if rx is None:
        raise NotFoundError("Prescription not found")
    if user.role != "admin" and rx.doctor_id != user.id:
        raise ForbiddenError("Only the prescribing doctor can modify this prescription")

    if data.status is not None:
        if data.status not in PRESCRIPTION_STATUSES:
            raise ValidationAppError(
                f"status must be one of: {', '.join(PRESCRIPTION_STATUSES)}"
            )
        rx.status = data.status
    if data.frequency_per_week is not None:
        rx.frequency_per_week = data.frequency_per_week
    if data.duration_weeks is not None:
        rx.duration_weeks = data.duration_weeks
    if data.notes is not None:
        rx.notes = data.notes
    if data.start_date is not None:
        rx.start_date = _parse_date(data.start_date)
    if data.end_date is not None:
        rx.end_date = _parse_date(data.end_date, "endDate")
    if data.condition_id is not None:
        rx.condition_id = _uuid(data.condition_id, "condition")

    if data.exercises is not None:
        # Replace the exercise list atomically.
        if not data.exercises:
            raise ValidationAppError("A prescription needs at least one exercise")
        for old in list(rx.exercises):
            await db.delete(old)
        await db.flush()
        for idx, spec in enumerate(data.exercises):
            eid = _uuid(spec.exercise_id, "exercise")
            ex = await db.scalar(
                select(Exercise).where(
                    Exercise.id == eid, Exercise.deleted_at.is_(None)
                )
            )
            if ex is None:
                raise NotFoundError(f"Exercise not found: {spec.exercise_id}")
            db.add(
                PrescriptionExercise(
                    prescription_id=rx.id,
                    exercise_id=ex.id,
                    target_reps=spec.target_reps or ex.target_reps,
                    target_sets=spec.target_sets or ex.target_sets,
                    order_index=idx,
                    doctor_notes=spec.doctor_notes,
                )
            )

    await record_audit(
        db,
        action="prescription_updated",
        actor_id=user.id,
        resource_type="prescription",
        resource_id=str(rx.id),
        details={"status": rx.status},
    )
    await db.flush()
    return resource("prescription", await _full_payload(db, rx))


@router.delete("/{prescription_id}")
async def delete_prescription(prescription_id: str, user: CurrentUser, db: DbSession):
    rid = _uuid(prescription_id, "prescription")
    rx = await db.scalar(
        select(Prescription).where(
            Prescription.id == rid, Prescription.deleted_at.is_(None)
        )
    )
    if rx is None:
        raise NotFoundError("Prescription not found")
    if user.role != "admin" and rx.doctor_id != user.id:
        raise ForbiddenError("Only the prescribing doctor can delete this prescription")
    rx.deleted_at = utcnow()
    rx.status = "Completed"
    await record_audit(
        db,
        action="prescription_deleted",
        actor_id=user.id,
        resource_type="prescription",
        resource_id=str(rx.id),
    )
    await db.flush()
    return ok(None, message="Prescription removed")
