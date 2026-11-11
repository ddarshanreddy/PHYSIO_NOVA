"""Session lifecycle — /api/v1/sessions (contract section 7)."""

from __future__ import annotations

import time
import uuid

from fastapi import APIRouter
from pydantic import Field
from sqlalchemy import select

from app.core.dependencies import CurrentUser, DbSession, PaginationDep
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError, ValidationAppError
from app.database.base import utcnow
from app.models import (
    DoctorPatientAssignment,
    Exercise,
    ExerciseSession,
    Prescription,
    PrescriptionExercise,
    SessionExercise,
    User,
)
from app.schemas.auth import CamelModel
from app.schemas.common import ok, resource
from app.schemas.domain import session_payload, user_names
from app.services.audit import record_audit
from app.services.notification import TYPE_NEW_REPORT, notify
from app.services.realtime import manager as realtime
from app.services.reports_service import generate_report
from app.services.ws_tickets import TICKET_TTL_SECONDS, issue_ticket

router = APIRouter(prefix="/sessions", tags=["sessions"])


class SessionStart(CamelModel):
    exercise_id: str
    prescription_id: str | None = None


class SessionComplete(CamelModel):
    reps_completed: int = Field(ge=0, le=1000)
    accuracy_score: float | None = Field(default=None, ge=0, le=100)
    duration_seconds: int | None = Field(default=None, ge=0, le=86400)
    posture_stability_score: float | None = Field(default=None, ge=0, le=100)
    range_of_motion_min: float | None = None
    range_of_motion_max: float | None = None
    feedback_events: list[str] = []
    status: str = "completed"  # completed | interrupted


def _uuid(value: str, what: str) -> uuid.UUID:
    try:
        return uuid.UUID(value)
    except (ValueError, TypeError):
        raise NotFoundError(f"Invalid {what} id")


async def _can_read(db, user: User, session: ExerciseSession) -> bool:
    if user.role == "admin" or user.id == session.patient_id:
        return True
    if user.role == "doctor":
        row = await db.scalar(
            select(DoctorPatientAssignment.id).where(
                DoctorPatientAssignment.doctor_id == user.id,
                DoctorPatientAssignment.patient_id == session.patient_id,
                DoctorPatientAssignment.is_active.is_(True),
            )
        )
        return row is not None
    return False


@router.post("", status_code=201)
async def start_session(data: SessionStart, user: CurrentUser, db: DbSession):
    """Patient begins an exercise session (status: in_progress)."""
    if user.role != "patient":
        raise ForbiddenError("Only patients can start exercise sessions")

    eid = _uuid(data.exercise_id, "exercise")
    exercise = await db.scalar(
        select(Exercise).where(Exercise.id == eid, Exercise.deleted_at.is_(None))
    )
    if exercise is None:
        raise NotFoundError("Exercise not found")

    target_reps = exercise.target_reps
    prescription_id = None
    pe_link: PrescriptionExercise | None = None
    if data.prescription_id:
        rid = _uuid(data.prescription_id, "prescription")
        rx = await db.scalar(
            select(Prescription).where(
                Prescription.id == rid,
                Prescription.patient_id == user.id,
                Prescription.deleted_at.is_(None),
            )
        )
        if rx is None:
            raise NotFoundError("Prescription not found")
        if rx.status != "Active":
            raise ConflictError("This prescription is not active")
        prescription_id = rx.id
        pe_link = await db.scalar(
            select(PrescriptionExercise).where(
                PrescriptionExercise.prescription_id == rx.id,
                PrescriptionExercise.exercise_id == eid,
            )
        )
        if pe_link is None:
            raise ValidationAppError(
                "Exercise is not part of this prescription"
            )
        target_reps = pe_link.target_reps

    session = ExerciseSession(
        patient_id=user.id,
        exercise_id=eid,
        prescription_id=prescription_id,
        status="in_progress",
        started_at=utcnow(),
        reps_target=target_reps,
        feedback_events=[],
    )
    db.add(session)
    await db.flush()
    db.add(
        SessionExercise(
            session_id=session.id,
            exercise_id=eid,
            prescription_exercise_id=pe_link.id if pe_link else None,
            order_index=0,
            target_reps=target_reps,
            status="in_progress",
        )
    )
    await db.flush()

    await realtime.broadcast(
        str(session.id),
        {
            "type": "session_state",
            "data": {
                "sessionId": str(session.id),
                "status": session.status,
                "repsTarget": session.reps_target,
                "repsCompleted": session.reps_completed,
            },
            "ts": time.time(),
        },
    )
    await db.refresh(session)  # populate selectin exercise relation
    names = await user_names(db, [user.id])
    return resource("session", session_payload(session, patient_name=names.get(user.id)))


@router.post("/{session_id}/ws-ticket", status_code=201)
async def issue_ws_ticket(session_id: str, user: CurrentUser, db: DbSession):
    """One-time short-lived ticket for WS /ws/rehab/{id} (contract addition —
    keeps JWTs out of URLs; ticket expires in 60s and can be used once)."""
    sid = _uuid(session_id, "session")
    session = await db.scalar(select(ExerciseSession).where(ExerciseSession.id == sid))
    if session is None:
        raise NotFoundError("Session not found")
    if not await _can_read(db, user, session):
        raise ForbiddenError("Not authorized for this session")
    ticket = issue_ticket(user.id)
    return ok(
        {
            "ticket": ticket,
            "expiresIn": TICKET_TTL_SECONDS,
            "sessionId": str(session.id),
            "wsPath": f"/ws/rehab/{session.id}",
        }
    )


@router.get("/{session_id}")
async def get_session(session_id: str, user: CurrentUser, db: DbSession):
    sid = _uuid(session_id, "session")
    session = await db.scalar(select(ExerciseSession).where(ExerciseSession.id == sid))
    if session is None:
        raise NotFoundError("Session not found")
    if not await _can_read(db, user, session):
        raise ForbiddenError("Not authorized for this session")
    names = await user_names(db, [session.patient_id])
    return resource("session", session_payload(session, patient_name=names.get(session.patient_id)))


@router.post("/{session_id}/complete")
async def complete_session(
    session_id: str, data: SessionComplete, user: CurrentUser, db: DbSession
):
    """Owner finalizes a session; also generates the immutable report."""
    sid = _uuid(session_id, "session")
    session = await db.scalar(select(ExerciseSession).where(ExerciseSession.id == sid))
    if session is None:
        raise NotFoundError("Session not found")
    if session.patient_id != user.id:
        raise ForbiddenError("Only the session owner can complete this session")
    if session.status in ("completed",):
        raise ConflictError("Session already completed")

    if data.status not in ("completed", "interrupted"):
        raise ValidationAppError("status must be 'completed' or 'interrupted'")
    if data.range_of_motion_min is not None and data.range_of_motion_max is not None:
        if data.range_of_motion_max < data.range_of_motion_min:
            raise ValidationAppError("rangeOfMotionMax must be >= rangeOfMotionMin")

    session.reps_completed = data.reps_completed
    session.accuracy_score = data.accuracy_score
    session.posture_stability_score = data.posture_stability_score
    session.range_of_motion_min = data.range_of_motion_min
    session.range_of_motion_max = data.range_of_motion_max
    session.feedback_events = list(data.feedback_events)
    session.duration_seconds = (
        data.duration_seconds
        if data.duration_seconds is not None
        else max(0, int((utcnow() - session.started_at).total_seconds()))
    )
    session.status = data.status
    session.ended_at = utcnow()

    # Update the per-exercise row.
    se = await db.scalar(
        select(SessionExercise).where(SessionExercise.session_id == session.id)
    )
    if se:
        se.reps_completed = data.reps_completed
        se.accuracy_score = data.accuracy_score
        se.duration_seconds = session.duration_seconds
        se.status = data.status

    report = None
    if data.status == "completed":
        report = await generate_report(db, session)
        if report.doctor_id:
            await notify(
                db,
                user_id=report.doctor_id,
                type=TYPE_NEW_REPORT,
                title="New session report available",
                body=f"A session report is ready for review.",
                data={"reportId": str(report.id), "sessionId": str(session.id)},
            )

    await record_audit(
        db,
        action="session_completed",
        actor_id=user.id,
        resource_type="session",
        resource_id=str(session.id),
        details={"status": data.status, "report_id": str(report.id) if report else None},
    )
    await db.flush()

    await realtime.broadcast(
        str(session.id),
        {
            "type": "session_state",
            "data": {
                "sessionId": str(session.id),
                "status": session.status,
                "repsCompleted": session.reps_completed,
                "accuracyScore": session.accuracy_score,
                "endedAt": session.ended_at.isoformat() if session.ended_at else None,
            },
            "ts": time.time(),
        },
    )

    names = await user_names(db, [session.patient_id])
    payload = session_payload(session, patient_name=names.get(session.patient_id))
    if report is not None:
        from app.schemas.domain import report_payload

        payload["report"] = report_payload(
            report,
            patient_name=names.get(session.patient_id),
            exercise_title=session.exercise.title if session.exercise else None,
        )
    return resource("session", payload)
