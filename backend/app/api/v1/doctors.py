"""Doctor endpoints — /api/v1/doctors/* (contract section 4)."""

from __future__ import annotations

import uuid
from datetime import date, datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import Field
from sqlalchemy import func, select

from app.core.dependencies import CurrentUser, DbSession, PaginationDep
from app.core.exceptions import NotFoundError, ValidationAppError
from app.core.permissions import require_verified_doctor
from app.models import (
    Condition,
    DoctorPatientAssignment,
    DoctorProfile,
    Exercise,
    Prescription,
    PrescriptionExercise,
    User,
)
from app.schemas.auth import CamelModel
from app.schemas.common import ok, resource
from app.schemas.domain import prescription_payload, user_names
from app.schemas.user import doctor_payload
from app.services import analytics_service
from app.services.audit import record_audit
from app.services.notification import TYPE_PRESCRIPTION_ASSIGNED, notify
from app.services.patient_context import load_patient_context, patient_profile_payload

router = APIRouter(prefix="/doctors", tags=["doctors"])

VerifiedDoctor = Annotated[User, Depends(require_verified_doctor)]


class AssignmentRequest(CamelModel):
    condition_id: str | None = None
    exercise_ids: list[str] = []
    notes: str | None = None
    start_date: str | None = None  # YYYY-MM-DD
    frequency_per_week: int | None = Field(default=None, ge=1, le=7)
    duration_weeks: int | None = Field(default=None, ge=1, le=52)


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValidationAppError("Invalid date — expected YYYY-MM-DD")


@router.get("/me")
async def doctor_me(doctor: VerifiedDoctor, db: DbSession):
    """Full DoctorProfile incl. activePatientsCount."""
    profile = await db.scalar(
        select(DoctorProfile).where(DoctorProfile.user_id == doctor.id)
    )
    count = int(
        await db.scalar(
            select(func.count())
            .select_from(DoctorPatientAssignment)
            .where(
                DoctorPatientAssignment.doctor_id == doctor.id,
                DoctorPatientAssignment.is_active.is_(True),
            )
        )
        or 0
    )
    return resource("doctor", doctor_payload(doctor, profile, active_patients_count=count))


@router.get("/patients")
async def doctor_patients(doctor: VerifiedDoctor, db: DbSession, page: PaginationDep):
    """Paginated patients assigned to this doctor."""
    base = (
        select(DoctorPatientAssignment)
        .where(
            DoctorPatientAssignment.doctor_id == doctor.id,
            DoctorPatientAssignment.is_active.is_(True),
        )
        .order_by(DoctorPatientAssignment.created_at.desc())
    )
    total = int(
        await db.scalar(
            select(func.count())
            .select_from(DoctorPatientAssignment)
            .where(
                DoctorPatientAssignment.doctor_id == doctor.id,
                DoctorPatientAssignment.is_active.is_(True),
            )
        )
        or 0
    )
    assignments = (
        await db.scalars(base.offset(page.offset).limit(page.limit))
    ).all()
    items = []
    for a in assignments:
        ctx = await load_patient_context(db, a.patient_id)
        if ctx is None:
            continue
        items.append(await patient_profile_payload(db, ctx))
    return ok(page.envelope(items, total))


@router.get("/patients/{patient_id}")
async def doctor_patient_detail(
    patient_id: str, doctor: VerifiedDoctor, db: DbSession
):
    """Patient detail — 404 (not 403) when not assigned, per contract."""
    pid = _uuid(patient_id, "patient")
    assigned = await db.scalar(
        select(DoctorPatientAssignment.id)
        .where(
            DoctorPatientAssignment.doctor_id == doctor.id,
            DoctorPatientAssignment.patient_id == pid,
            DoctorPatientAssignment.is_active.is_(True),
        )
        .limit(1)
    )
    if assigned is None:
        raise NotFoundError("Patient not found")
    ctx = await load_patient_context(db, pid)
    if ctx is None:
        raise NotFoundError("Patient not found")
    return resource("patient", await patient_profile_payload(db, ctx))


@router.post("/patients/{patient_id}/assignments", status_code=201)
async def create_assignment(
    patient_id: str,
    data: AssignmentRequest,
    doctor: VerifiedDoctor,
    db: DbSession,
    current_user: CurrentUser,
):
    """Assign/adjust a condition (+ optional exercise program) for a patient."""
    pid = _uuid(patient_id, "patient")
    ctx = await load_patient_context(db, pid)
    if ctx is None:
        raise NotFoundError("Patient not found")

    condition_id: uuid.UUID | None = None
    if data.condition_id:
        condition_id = _uuid(data.condition_id, "condition")
        cond = await db.scalar(
            select(Condition).where(
                Condition.id == condition_id, Condition.deleted_at.is_(None)
            )
        )
        if cond is None:
            raise NotFoundError("Condition not found")

    exercise_ids: list[uuid.UUID] = []
    exercises: list[Exercise] = []
    for raw in data.exercise_ids:
        eid = _uuid(raw, "exercise")
        ex = await db.scalar(
            select(Exercise).where(Exercise.id == eid, Exercise.deleted_at.is_(None))
        )
        if ex is None:
            raise NotFoundError(f"Exercise not found: {raw}")
        exercise_ids.append(eid)
        exercises.append(ex)

    start_date = _parse_date(data.start_date) or datetime.now(timezone.utc).date()

    # One active assignment per doctor+patient: update in place or create.
    assignment = await db.scalar(
        select(DoctorPatientAssignment).where(
            DoctorPatientAssignment.doctor_id == doctor.id,
            DoctorPatientAssignment.patient_id == pid,
            DoctorPatientAssignment.is_active.is_(True),
        )
    )
    if assignment is None:
        assignment = DoctorPatientAssignment(doctor_id=doctor.id, patient_id=pid)
        db.add(assignment)
    if condition_id:
        assignment.condition_id = condition_id
    if data.notes is not None:
        assignment.notes = data.notes
    assignment.start_date = start_date
    assignment.is_active = True
    await db.flush()

    prescription = None
    if exercise_ids:
        # exerciseIds imply an active program (documented default cadence).
        prescription = Prescription(
            patient_id=pid,
            doctor_id=doctor.id,
            condition_id=condition_id or assignment.condition_id,
            notes=data.notes,
            frequency_per_week=data.frequency_per_week or 3,
            duration_weeks=data.duration_weeks or 4,
            start_date=start_date,
            status="Active",
        )
        db.add(prescription)
        await db.flush()
        for idx, ex in enumerate(exercises):
            db.add(
                PrescriptionExercise(
                    prescription_id=prescription.id,
                    exercise_id=ex.id,
                    target_reps=ex.target_reps,
                    target_sets=ex.target_sets,
                    order_index=idx,
                )
            )
        await notify(
            db,
            user_id=pid,
            type=TYPE_PRESCRIPTION_ASSIGNED,
            title="New exercise program assigned",
            body=f"{doctor.full_name} assigned {len(exercises)} exercise(s) to your plan.",
            data={"prescriptionId": str(prescription.id)},
        )

    await record_audit(
        db,
        action="assignment_upserted",
        actor_id=current_user.id,
        resource_type="assignment",
        resource_id=str(assignment.id),
        details={"patient_id": str(pid), "exercise_count": len(exercise_ids)},
    )
    await db.flush()

    payload = {
        "assignment": {
            "id": str(assignment.id),
            "patientId": str(assignment.patient_id),
            "doctorId": str(assignment.doctor_id),
            "conditionId": str(assignment.condition_id) if assignment.condition_id else None,
            "notes": assignment.notes,
            "startDate": assignment.start_date.isoformat() if assignment.start_date else None,
            "isActive": assignment.is_active,
            "exerciseIds": [str(e) for e in exercise_ids],
            "prescriptionId": str(prescription.id) if prescription else None,
        }
    }
    return resource("assignment", payload["assignment"])


@router.get("/dashboard")
async def doctor_dashboard(doctor: VerifiedDoctor, db: DbSession):
    """Aggregate KPIs (DoctorAnalytics shape)."""
    analytics = await analytics_service.doctor_analytics(db, doctor.id)
    return resource("analytics", analytics)


@router.get("/patients/{patient_id}/prescriptions")
async def doctor_patient_prescriptions(
    patient_id: str, doctor: VerifiedDoctor, db: DbSession, page: PaginationDep
):
    """Prescriptions written by this doctor for one of their patients."""
    pid = _uuid(patient_id, "patient")
    assigned = await db.scalar(
        select(DoctorPatientAssignment.id)
        .where(
            DoctorPatientAssignment.doctor_id == doctor.id,
            DoctorPatientAssignment.patient_id == pid,
            DoctorPatientAssignment.is_active.is_(True),
        )
        .limit(1)
    )
    if assigned is None:
        raise NotFoundError("Patient not found")

    count_stmt = (
        select(func.count())
        .select_from(Prescription)
        .where(
            Prescription.patient_id == pid,
            Prescription.doctor_id == doctor.id,
            Prescription.deleted_at.is_(None),
        )
    )
    total = int(await db.scalar(count_stmt) or 0)
    rows = (
        await db.scalars(
            select(Prescription)
            .where(
                Prescription.patient_id == pid,
                Prescription.doctor_id == doctor.id,
                Prescription.deleted_at.is_(None),
            )
            .order_by(Prescription.created_at.desc())
            .offset(page.offset)
            .limit(page.limit)
        )
    ).all()
    names = await user_names(db, [r.patient_id for r in rows] + [r.doctor_id for r in rows])
    items = [
        prescription_payload(
            r,
            patient_name=names.get(r.patient_id),
            doctor_name=names.get(r.doctor_id),
        )
        for r in rows
    ]
    return ok(page.envelope(items, total))


def _uuid(value: str, what: str) -> uuid.UUID:
    try:
        return uuid.UUID(value)
    except (ValueError, TypeError):
        raise NotFoundError(f"Invalid {what} id")
