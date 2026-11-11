"""Session report generation — immutable, measurement-derived, rule-based insights."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    DoctorPatientAssignment,
    ExerciseSession,
    ProgressReport,
    SessionExercise,
)


def _insights(session: ExerciseSession, target: int | None) -> list[str]:
    """Deterministic, honest insights derived only from measured values."""
    out: list[str] = []
    acc = session.accuracy_score
    if acc is not None:
        if acc >= 90:
            out.append(f"High movement accuracy ({acc}%) — technique was consistent.")
        elif acc >= 70:
            out.append(
                f"Accuracy {acc}% — review the flagged segments before increasing load."
            )
        else:
            out.append(
                f"Accuracy {acc}% — consider fewer repetitions with a focus on form."
            )
    if target:
        if session.reps_completed >= target:
            out.append(f"Completed all {target} prescribed repetitions.")
        else:
            out.append(
                f"Completed {session.reps_completed} of {target} prescribed repetitions."
            )
    elif session.reps_completed:
        out.append(f"Completed {session.reps_completed} repetitions.")
    stability = session.posture_stability_score
    if stability is not None:
        if stability >= 85:
            out.append(f"Posture remained stable ({stability}%).")
        else:
            out.append(f"Posture stability was {stability}% — slow down the tempo.")
    if session.status == "interrupted":
        out.append("The session was interrupted before completion.")
    if not out:
        out.append("No quantitative measurements were captured for this session.")
    return out


async def generate_report(
    db: AsyncSession, session: ExerciseSession
) -> ProgressReport:
    """Create the immutable report for a finished session (idempotent)."""
    existing = await db.scalar(
        select(ProgressReport).where(ProgressReport.session_id == session.id)
    )
    if existing:
        return existing

    # Prescription target (if the session came from a prescription)
    target = session.reps_target
    se = await db.scalar(
        select(SessionExercise).where(
            SessionExercise.session_id == session.id,
            SessionExercise.order_index == 0,
        )
    )
    if se is None:
        se = await db.scalar(
            select(SessionExercise).where(SessionExercise.session_id == session.id)
        )
    if target is None and se is not None:
        target = se.target_reps

    acc = session.accuracy_score
    if acc is not None and target:
        correct = round(session.reps_completed * acc / 100)
        correct = min(correct, session.reps_completed)
        incorrect = session.reps_completed - correct
    else:
        correct = 0
        incorrect = 0

    completion_pct = (
        round(min(session.reps_completed / target, 1.0) * 100, 1) if target else None
    )
    summary: dict[str, Any] = {
        "accuracy_measured": acc is not None,
        "exercise_target_reps": target,
        "completion_percent": completion_pct,
        # No joint-specific reference ranges are configured yet — stays null
        # instead of fabricating a clinical number.
        "rom_achievement_percent": None,
        "posture_measured": session.posture_stability_score is not None,
    }

    # Assigned doctor (for review); null when the patient has no doctor.
    doctor_id = await db.scalar(
        select(DoctorPatientAssignment.doctor_id)
        .where(
            DoctorPatientAssignment.patient_id == session.patient_id,
            DoctorPatientAssignment.is_active.is_(True),
        )
        .order_by(DoctorPatientAssignment.created_at.desc())
        .limit(1)
    )

    report = ProgressReport(
        session_id=session.id,
        patient_id=session.patient_id,
        doctor_id=doctor_id,
        version=1,
        duration_seconds=session.duration_seconds,
        reps_completed=session.reps_completed,
        correct_reps=correct,
        incorrect_reps=incorrect,
        posture_accuracy=acc,
        summary=summary,
        ai_insights=_insights(session, target),
    )
    db.add(report)
    await db.flush()
    # Populate selectin relations (session/feedback) for immediate serialization.
    await db.refresh(report)
    return report
