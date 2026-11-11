"""Appointments — /api/v1/appointments (contract section 10 + availability addition).

Auth: patient (own), doctor (own schedule), admin (all).
"""

from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, Query
from sqlalchemy import func, select

from app.core.dependencies import CurrentUser, DbSession, PaginationDep
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError, ValidationAppError
from app.core.permissions import has_assignment, parse_uuid
from app.database.base import utcnow
from app.models import Appointment, User
from app.schemas.auth import CamelModel
from app.schemas.common import ok, resource
from app.schemas.domain import (
    APPOINTMENT_STATUSES,
    APPOINTMENT_TYPES,
    appointment_payload,
    user_names,
)
from app.services.audit import record_audit
from app.services import notification as notify_service

router = APIRouter(prefix="/appointments", tags=["appointments"])

ACTIVE_STATUSES = ["Scheduled", "In Progress"]
BUSINESS_START = 9  # 09:00 UTC
BUSINESS_END = 17  # 17:00 UTC
SLOT_MINUTES = 30


class AppointmentIn(CamelModel):
    patient_id: str | None = None
    doctor_id: str | None = None
    date_time: str
    type: str
    notes: str | None = None
    meeting_url: str | None = None


class AppointmentPatch(CamelModel):
    status: str | None = None
    date_time: str | None = None
    type: str | None = None
    notes: str | None = None
    meeting_url: str | None = None


def _parse_dt(value: str, what: str = "dateTime") -> datetime:
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00").replace("z", "+00:00"))
    except (ValueError, TypeError):
        raise ValidationAppError(f"Invalid {what} — expected ISO-8601")
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _parse_bound(value: str, what: str, *, end_of_day: bool) -> datetime:
    try:
        day = date.fromisoformat(value)
    except (ValueError, TypeError):
        dt = _parse_dt(value, what)
        return dt
    if end_of_day:
        return datetime(day.year, day.month, day.day, tzinfo=timezone.utc) + timedelta(days=1)
    return datetime(day.year, day.month, day.day, tzinfo=timezone.utc)


async def _names(db, rows: list[Appointment]) -> dict[str, str]:
    ids = {a.patient_id for a in rows} | {a.doctor_id for a in rows}
    return await user_names(db, ids)


@router.get("/availability")
async def availability(
    user: CurrentUser,
    db: DbSession,
    doctor_id: str = Query(..., alias="doctorId"),
    date: str = Query(..., description="YYYY-MM-DD"),
):
    """Free 30-minute slots for a doctor on a given day (09:00-17:00 UTC).

    Contract addition — any authenticated user (patients need an active
    assignment to the doctor; admins unrestricted).
    """
    did = parse_uuid(doctor_id, what="doctor")
    try:
        day = datetime.strptime(date, "%Y-%m-%d").date()
    except ValueError:
        raise ValidationAppError("Invalid date — expected YYYY-MM-DD")

    doctor = await db.get(User, did)
    if doctor is None or doctor.role != "doctor":
        raise NotFoundError("Doctor not found")
    if not doctor.is_verified:
        raise ForbiddenError("Doctor account is not verified")
    if user.role == "patient" and not await has_assignment(db, did, user.id):
        raise ForbiddenError("You are not assigned to this doctor")

    day_start = datetime(day.year, day.month, day.day, tzinfo=timezone.utc)
    day_end = day_start + timedelta(days=1)
    busy_rows = (
        await db.scalars(
            select(Appointment.date_time).where(
                Appointment.doctor_id == did,
                Appointment.status.in_(ACTIVE_STATUSES),
                Appointment.date_time >= day_start,
                Appointment.date_time < day_end,
            )
        )
    ).all()
    busy = {b if b.tzinfo else b.replace(tzinfo=timezone.utc) for b in busy_rows}

    slots: list[str] = []
    for hour in range(BUSINESS_START, BUSINESS_END):
        for minute in (0, SLOT_MINUTES):
            start = day_start.replace(hour=hour, minute=minute)
            if start not in busy:
                slots.append(start.isoformat().replace("+00:00", "Z"))
    return ok({"doctorId": doctor_id, "date": date, "slots": slots})


@router.get("")
async def list_appointments(
    user: CurrentUser,
    db: DbSession,
    page: PaginationDep,
    status: str | None = None,
    from_: str | None = Query(None, alias="from"),
    to: str | None = None,
    patient_id: str | None = None,
):
    if status is not None and status not in APPOINTMENT_STATUSES:
        raise ValidationAppError(f"Invalid status — expected one of {APPOINTMENT_STATUSES}")

    stmt = select(Appointment)
    count_stmt = select(func.count()).select_from(Appointment)

    if user.role == "patient":
        stmt = stmt.where(Appointment.patient_id == user.id)
        count_stmt = count_stmt.where(Appointment.patient_id == user.id)
    elif user.role == "doctor":
        stmt = stmt.where(Appointment.doctor_id == user.id)
        count_stmt = count_stmt.where(Appointment.doctor_id == user.id)

    if patient_id:
        pid = parse_uuid(patient_id, what="patient")
        if user.role == "doctor" and not await has_assignment(db, user.id, pid):
            raise ForbiddenError("You are not assigned to this patient")
        if user.role == "patient" and pid != user.id:
            raise ForbiddenError("You may only view your own appointments")
        stmt = stmt.where(Appointment.patient_id == pid)
        count_stmt = count_stmt.where(Appointment.patient_id == pid)

    if status:
        stmt = stmt.where(Appointment.status == status)
        count_stmt = count_stmt.where(Appointment.status == status)
    if from_:
        bound = _parse_bound(from_, "from", end_of_day=False)
        stmt = stmt.where(Appointment.date_time >= bound)
        count_stmt = count_stmt.where(Appointment.date_time >= bound)
    if to:
        bound = _parse_bound(to, "to", end_of_day=True)
        stmt = stmt.where(Appointment.date_time < bound)
        count_stmt = count_stmt.where(Appointment.date_time < bound)

    total = int(await db.scalar(count_stmt) or 0)
    rows = (
        await db.scalars(
            stmt.order_by(Appointment.date_time).offset(page.offset).limit(page.limit)
        )
    ).all()
    names = await _names(db, rows)
    items = [
        appointment_payload(
            a, patient_name=names.get(a.patient_id), doctor_name=names.get(a.doctor_id)
        )
        for a in rows
    ]
    return ok(page.envelope(items, total))


@router.post("", status_code=201)
async def create_appointment(body: AppointmentIn, user: CurrentUser, db: DbSession):
    if body.type not in APPOINTMENT_TYPES:
        raise ValidationAppError(f"Invalid type — expected one of {APPOINTMENT_TYPES}")

    date_time = _parse_dt(body.date_time)

    # Resolve participants by role.
    if user.role == "doctor":
        if not body.patient_id:
            raise ValidationAppError("patientId is required for doctor-created appointments")
        pid = parse_uuid(body.patient_id, what="patient")
        patient = await db.get(User, pid)
        if patient is None or patient.role != "patient":
            raise NotFoundError("Patient not found")
        if not await has_assignment(db, user.id, pid):
            raise ForbiddenError("You are not assigned to this patient")
        did = user.id
        creator = user.id
    elif user.role == "patient":
        if not body.doctor_id:
            raise ValidationAppError("doctorId is required for patient-requested appointments")
        did = parse_uuid(body.doctor_id, what="doctor")
        doctor = await db.get(User, did)
        if doctor is None or doctor.role != "doctor":
            raise NotFoundError("Doctor not found")
        if not await has_assignment(db, did, user.id):
            raise ForbiddenError("You are not assigned to this doctor")
        pid = user.id
        creator = user.id
    else:
        raise ForbiddenError("Administrators cannot schedule appointments directly")

    # Slot conflict for the doctor.
    clash = await db.scalar(
        select(func.count(Appointment.id)).where(
            Appointment.doctor_id == did,
            Appointment.date_time == date_time,
            Appointment.status.in_(ACTIVE_STATUSES),
        )
    )
    if int(clash or 0) > 0:
        raise ConflictError("That slot is already booked")

    appt = Appointment(
        patient_id=pid,
        doctor_id=did,
        date_time=date_time,
        type=body.type,
        status="Scheduled",
        meeting_url=body.meeting_url,
        notes=body.notes,
        created_by_id=creator,
    )
    db.add(appt)
    await db.flush()

    # Notify the counterpart party.
    if user.role == "doctor":
        await notify_service.notify(
            db,
            user_id=pid,
            type=notify_service.TYPE_APPOINTMENT_SCHEDULED,
            title="Appointment scheduled",
            body=f"Your doctor scheduled an appointment for {date_time.isoformat()}",
            data={"appointmentId": str(appt.id), "status": "Scheduled"},
        )
    else:
        await notify_service.notify(
            db,
            user_id=did,
            type=notify_service.TYPE_APPOINTMENT_SCHEDULED,
            title="Appointment requested",
            body=f"{user.full_name} requested an appointment at {date_time.isoformat()}",
            data={"appointmentId": str(appt.id), "status": "Scheduled"},
        )

    await record_audit(
        db,
        actor_id=user.id,
        action="appointment.create",
        resource_type="appointment",
        resource_id=str(appt.id),
        details={"type": body.type, "dateTime": date_time.isoformat()},
    )

    names = await _names(db, [appt])
    return resource(
        "appointment",
        appointment_payload(
            appt, patient_name=names.get(appt.patient_id), doctor_name=names.get(appt.doctor_id)
        ),
    )


@router.patch("/{appointment_id}")
async def update_appointment(
    appointment_id: str, body: AppointmentPatch, user: CurrentUser, db: DbSession
):
    """Status/meeting/notes updates (any participant or admin); dateTime/type
    changes restricted to the doctor participant or admin (documented addition).
    """
    aid = parse_uuid(appointment_id, what="appointment")
    appt = await db.get(Appointment, aid)
    if appt is None:
        raise NotFoundError("Appointment not found")
    if user.role == "patient" and appt.patient_id != user.id:
        raise ForbiddenError("You are not part of this appointment")
    if user.role == "doctor" and appt.doctor_id != user.id:
        raise ForbiddenError("You are not part of this appointment")

    changes: dict[str, object] = {}

    if body.status is not None:
        if body.status not in APPOINTMENT_STATUSES:
            raise ValidationAppError(
                f"Invalid status — expected one of {APPOINTMENT_STATUSES}"
            )
        if appt.status in ("Completed", "Cancelled"):
            raise ConflictError(f"Appointment is already {appt.status.lower()}")
        if body.status != appt.status:
            allowed = {
                "Scheduled": ("In Progress", "Cancelled"),
                "In Progress": ("Completed", "Cancelled"),
            }[appt.status]
            if body.status not in allowed:
                raise ConflictError(
                    f"Cannot change status from {appt.status} to {body.status}"
                )
            appt.status = body.status
            changes["status"] = body.status
            if body.status == "Cancelled":
                appt.cancelled_at = utcnow()

    if body.date_time is not None:
        new_dt = _parse_dt(body.date_time)
        current = (
            appt.date_time
            if appt.date_time.tzinfo
            else appt.date_time.replace(tzinfo=timezone.utc)
        )
        if new_dt != current:
            if user.role != "admin" and user.id != appt.doctor_id:
                raise ForbiddenError("Only the doctor or an administrator may reschedule")
            if appt.status not in ("Scheduled", "In Progress"):
                raise ConflictError("Only active appointments can be rescheduled")
            clash = await db.scalar(
                select(func.count(Appointment.id)).where(
                    Appointment.doctor_id == appt.doctor_id,
                    Appointment.date_time == new_dt,
                    Appointment.status.in_(ACTIVE_STATUSES),
                    Appointment.id != appt.id,
                )
            )
            if int(clash or 0) > 0:
                raise ConflictError("That slot is already booked")
            appt.date_time = new_dt
            changes["dateTime"] = new_dt.isoformat()

    if body.type is not None:
        if body.type not in APPOINTMENT_TYPES:
            raise ValidationAppError(f"Invalid type — expected one of {APPOINTMENT_TYPES}")
        appt.type = body.type
        changes["type"] = body.type
    if body.notes is not None:
        appt.notes = body.notes
        changes["notes"] = True
    if body.meeting_url is not None:
        if user.role == "patient":
            raise ForbiddenError("Only the doctor or an administrator may set the meeting URL")
        appt.meeting_url = body.meeting_url
        changes["meetingUrl"] = True

    if not changes:
        await db.flush()
        names = await _names(db, [appt])
        return resource(
            "appointment",
            appointment_payload(
                appt,
                patient_name=names.get(appt.patient_id),
                doctor_name=names.get(appt.doctor_id),
            ),
        )

    counterpart = appt.patient_id if user.id == appt.doctor_id else appt.doctor_id
    await notify_service.notify(
        db,
        user_id=counterpart,
        type=notify_service.TYPE_APPOINTMENT_UPDATED,
        title="Appointment updated",
        body=f"Appointment {appt.status} for {appt.date_time.isoformat()}",
        data={"appointmentId": str(appt.id), "status": appt.status},
    )
    await record_audit(
        db,
        actor_id=user.id,
        action="appointment.update",
        resource_type="appointment",
        resource_id=str(appt.id),
        details=changes,
    )
    await db.flush()
    names = await _names(db, [appt])
    return resource(
        "appointment",
        appointment_payload(
            appt, patient_name=names.get(appt.patient_id), doctor_name=names.get(appt.doctor_id)
        ),
    )
