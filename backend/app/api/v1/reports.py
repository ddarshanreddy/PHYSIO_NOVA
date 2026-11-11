"""Progress reports — /api/v1/reports (contract section 8 + sign-off/feedback)."""

from __future__ import annotations

import uuid
from datetime import date, datetime, timezone

from fastapi import APIRouter, Query, Response
from pydantic import Field
from sqlalchemy import func, select

from app.core.dependencies import CurrentUser, DbSession, PaginationDep
from app.core.exceptions import AppError, ForbiddenError, NotFoundError, ValidationAppError
from app.database.base import utcnow
from app.models import (
    DoctorFeedback,
    DoctorPatientAssignment,
    ProgressReport,
    User,
)
from app.schemas.auth import CamelModel
from app.schemas.common import ok, resource
from app.schemas.domain import report_payload, user_names
from app.services.audit import record_audit
from app.services.notification import TYPE_DOCTOR_FEEDBACK, notify
from app.services.report_pdf import build_report_csv, build_report_pdf

router = APIRouter(prefix="/reports", tags=["reports"])


class FeedbackIn(CamelModel):
    notes: str = Field(min_length=1, max_length=4000)


def _uuid(value: str, what: str) -> uuid.UUID:
    try:
        return uuid.UUID(value)
    except (ValueError, TypeError):
        raise NotFoundError(f"Invalid {what} id")


async def _involved(db, user: User, report: ProgressReport) -> bool:
    if user.role == "admin" or user.id in (report.patient_id, report.doctor_id):
        return True
    if user.role == "doctor":
        row = await db.scalar(
            select(DoctorPatientAssignment.id).where(
                DoctorPatientAssignment.doctor_id == user.id,
                DoctorPatientAssignment.patient_id == report.patient_id,
                DoctorPatientAssignment.is_active.is_(True),
            )
        )
        return row is not None
    return False


async def _payload(db, report: ProgressReport) -> dict:
    names = await user_names(db, [report.patient_id, report.doctor_id or report.patient_id])
    session = report.session
    title = session.exercise.title if session and session.exercise else None
    return report_payload(
        report,
        patient_name=names.get(report.patient_id),
        doctor_name=names.get(report.doctor_id) if report.doctor_id else None,
        exercise_title=title,
    )


@router.get("")
async def list_reports(
    user: CurrentUser,
    db: DbSession,
    page: PaginationDep,
    patient_id: str | None = None,
    therapist_sign_off: bool | None = None,
    from_: str | None = Query(default=None, alias="from"),
    to: str | None = None,
):
    """Paginated reports (doctor/admin filters; patients get their own)."""
    stmt = select(ProgressReport)
    count_stmt = select(func.count()).select_from(ProgressReport)

    if user.role == "patient":
        stmt = stmt.where(ProgressReport.patient_id == user.id)
        count_stmt = count_stmt.where(ProgressReport.patient_id == user.id)
    elif user.role == "doctor":
        assigned = select(DoctorPatientAssignment.patient_id).where(
            DoctorPatientAssignment.doctor_id == user.id,
            DoctorPatientAssignment.is_active.is_(True),
        )
        scope = (ProgressReport.doctor_id == user.id) | (
            ProgressReport.patient_id.in_(assigned)
        )
        stmt = stmt.where(scope)
        count_stmt = count_stmt.where(scope)

    if patient_id:
        pid = _uuid(patient_id, "patient")
        stmt = stmt.where(ProgressReport.patient_id == pid)
        count_stmt = count_stmt.where(ProgressReport.patient_id == pid)
    if therapist_sign_off is not None:
        stmt = stmt.where(ProgressReport.therapist_sign_off.is_(therapist_sign_off))
        count_stmt = count_stmt.where(
            ProgressReport.therapist_sign_off.is_(therapist_sign_off)
        )
    if from_:
        stmt = stmt.where(ProgressReport.created_at >= _dt(from_, start=True))
        count_stmt = count_stmt.where(ProgressReport.created_at >= _dt(from_, start=True))
    if to:
        stmt = stmt.where(ProgressReport.created_at < _dt(to, start=False))
        count_stmt = count_stmt.where(ProgressReport.created_at < _dt(to, start=False))

    total = int(await db.scalar(count_stmt) or 0)
    rows = (
        await db.scalars(
            stmt.order_by(ProgressReport.created_at.desc())
            .offset(page.offset)
            .limit(page.limit)
        )
    ).all()
    names = await user_names(db, [r.patient_id for r in rows] + [r.doctor_id for r in rows if r.doctor_id])
    items = []
    for r in rows:
        session = r.session
        title = session.exercise.title if session and session.exercise else None
        items.append(
            report_payload(
                r,
                patient_name=names.get(r.patient_id),
                doctor_name=names.get(r.doctor_id) if r.doctor_id else None,
                exercise_title=title,
            )
        )
    return ok(page.envelope(items, total))


def _dt(value: str, *, start: bool) -> datetime:
    try:
        d = date.fromisoformat(value)
    except ValueError:
        raise ValidationAppError("Invalid date filter — expected YYYY-MM-DD")
    if start:
        return datetime(d.year, d.month, d.day, tzinfo=timezone.utc)
    from datetime import timedelta

    return datetime(d.year, d.month, d.day, tzinfo=timezone.utc) + timedelta(days=1)


@router.get("/{report_id}")
async def get_report(report_id: str, user: CurrentUser, db: DbSession):
    rid = _uuid(report_id, "report")
    report = await db.scalar(select(ProgressReport).where(ProgressReport.id == rid))
    if report is None:
        raise NotFoundError("Report not found")
    if not await _involved(db, user, report):
        raise ForbiddenError("Not authorized for this report")
    return resource("report", await _payload(db, report))


@router.get("/{report_id}/export")
async def export_report(
    report_id: str, user: CurrentUser, db: DbSession, format: str = "pdf"
):
    """PDF/CSV download with Content-Disposition attachment."""
    rid = _uuid(report_id, "report")
    report = await db.scalar(select(ProgressReport).where(ProgressReport.id == rid))
    if report is None:
        raise NotFoundError("Report not found")
    if not await _involved(db, user, report):
        raise ForbiddenError("Not authorized for this report")

    payload = await _payload(db, report)
    names = await user_names(db, [report.patient_id, report.doctor_id or report.patient_id])
    patient_name = names.get(report.patient_id, "")
    doctor_name = names.get(report.doctor_id) if report.doctor_id else None
    session = report.session
    title = session.exercise.title if session and session.exercise else None

    fmt = format.lower()
    if fmt == "pdf":
        data = build_report_pdf(
            payload,
            patient_name=patient_name or "Patient",
            doctor_name=doctor_name,
            exercise_title=title,
        )
        media = "application/pdf"
        ext = "pdf"
    elif fmt == "csv":
        data = build_report_csv(payload)
        media = "text/csv"
        ext = "csv"
    else:
        raise ValidationAppError("format must be 'pdf' or 'csv'")

    filename = f"physionova-report-{str(report.id)[:8]}.{ext}"
    return Response(
        content=data,
        media_type=media,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/{report_id}/signoff")
async def sign_off_report(report_id: str, user: CurrentUser, db: DbSession):
    """Therapist sign-off — assigned doctor or admin only."""
    rid = _uuid(report_id, "report")
    report = await db.scalar(select(ProgressReport).where(ProgressReport.id == rid))
    if report is None:
        raise NotFoundError("Report not found")
    if user.role not in ("admin", "doctor"):
        raise ForbiddenError("Clinician role required")
    if user.role == "doctor":
        row = await db.scalar(
            select(DoctorPatientAssignment.id).where(
                DoctorPatientAssignment.doctor_id == user.id,
                DoctorPatientAssignment.patient_id == report.patient_id,
                DoctorPatientAssignment.is_active.is_(True),
            )
        )
        if row is None and report.doctor_id != user.id:
            raise ForbiddenError("Not your patient")
    if report.therapist_sign_off:
        raise AppError("Report already signed off", status_code=409, code="conflict")

    report.therapist_sign_off = True
    report.signed_off_at = utcnow()
    if report.doctor_id is None:
        report.doctor_id = user.id if user.role == "doctor" else report.doctor_id
    await record_audit(
        db,
        action="report_signed_off",
        actor_id=user.id,
        resource_type="report",
        resource_id=str(report.id),
    )
    await db.flush()
    return resource("report", await _payload(db, report))


@router.post("/{report_id}/feedback", status_code=201)
async def add_feedback(
    report_id: str, data: FeedbackIn, user: CurrentUser, db: DbSession
):
    """Append-only clinician feedback (amendments to an immutable report)."""
    rid = _uuid(report_id, "report")
    report = await db.scalar(select(ProgressReport).where(ProgressReport.id == rid))
    if report is None:
        raise NotFoundError("Report not found")
    if user.role not in ("admin", "doctor"):
        raise ForbiddenError("Clinician role required")
    if user.role == "doctor":
        row = await db.scalar(
            select(DoctorPatientAssignment.id).where(
                DoctorPatientAssignment.doctor_id == user.id,
                DoctorPatientAssignment.patient_id == report.patient_id,
                DoctorPatientAssignment.is_active.is_(True),
            )
        )
        if row is None and report.doctor_id != user.id:
            raise ForbiddenError("Not your patient")

    fb = DoctorFeedback(report_id=report.id, doctor_id=user.id, notes=data.notes)
    db.add(fb)
    if report.doctor_id is None and user.role == "doctor":
        report.doctor_id = user.id
    await notify(
        db,
        user_id=report.patient_id,
        type=TYPE_DOCTOR_FEEDBACK,
        title="Clinician feedback on your session",
        body=data.notes[:200],
        data={"reportId": str(report.id)},
    )
    await record_audit(
        db,
        action="report_feedback_added",
        actor_id=user.id,
        resource_type="report",
        resource_id=str(report.id),
    )
    await db.flush()
    return resource(
        "feedback",
        {
            "id": str(fb.id),
            "reportId": str(report.id),
            "doctorId": str(fb.doctor_id),
            "notes": fb.notes,
            "createdAt": fb.created_at.isoformat() if fb.created_at else None,
        },
        message="Feedback added",
    )
