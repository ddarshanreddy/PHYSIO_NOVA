"""Payload builders for domain objects — exact frontend interface shapes.

Builders are pure: names/relations are pre-resolved by callers (batch user
lookups) to avoid N+1 queries.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Any, Iterable

from app.database.base import ensure_utc
from app.models import (
    Appointment,
    Condition,
    Exercise,
    ExerciseSession,
    Prescription,
    ProgressReport,
)

# Frontend BodyRegion enum — keep catalog data aligned with it.
BODY_REGIONS = [
    "Cervical Spine",
    "Lumbar Spine",
    "Knee",
    "Shoulder",
    "Ankle & Foot",
    "Elbow & Forearm",
    "Pelvis & Hip",
]

APPOINTMENT_TYPES = ["Virtual Telehealth", "In-Clinic Evaluation", "Follow-up Review"]
APPOINTMENT_STATUSES = ["Scheduled", "In Progress", "Completed", "Cancelled"]

PRESCRIPTION_STATUSES = ["Active", "Completed", "Paused"]


def iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    return ensure_utc(value).isoformat()


def iso_date(value: date | None) -> str | None:
    return value.isoformat() if value else None


def _sid(value: uuid.UUID | str | None) -> str | None:
    return str(value) if value else None


async def user_names(db, ids: Iterable[uuid.UUID]) -> dict[uuid.UUID, str]:
    """Batch-fetch id -> fullName (never leaks emails)."""
    ids = {i for i in ids if i}
    if not ids:
        return {}
    from sqlalchemy import select

    from app.models import User

    rows = (await db.execute(select(User.id, User.full_name).where(User.id.in_(ids)))).all()
    return {r[0]: r[1] for r in rows}


# ---------------------------------------------------------------------------
# Catalog
# ---------------------------------------------------------------------------

def condition_payload(cond: Condition) -> dict[str, Any]:
    ex = cond.recommended_exercise  # selectin-loaded
    return {
        "id": _sid(cond.id),
        "name": cond.name,
        "subCategory": cond.sub_category,
        "description": cond.description,
        "bodyRegion": cond.body_region,
        "defaultExerciseId": _sid(cond.recommended_exercise_id),
        "defaultExerciseName": ex.title if ex else None,
        "exerciseInstructions": cond.exercise_instructions or [],
        "safetyPrecautions": cond.safety_precautions or [],
        "contraindications": cond.contraindications or [],
        "rehabGoals": cond.rehab_goals or [],
    }


def exercise_payload(
    ex: Exercise, *, assigned_doctor_name: str | None = None
) -> dict[str, Any]:
    video_url = ex.video_url
    thumb = ex.thumbnail_url
    if not video_url and ex.videos:
        primary = next((v for v in ex.videos if v.is_primary), ex.videos[0])
        video_url = primary.download_url
    cond_name = ex.condition.name if ex.condition else None
    return {
        "id": _sid(ex.id),
        "title": ex.title,
        "conditionId": _sid(ex.condition_id),
        "conditionName": cond_name,
        "bodyRegion": ex.body_region,
        "description": ex.description,
        "videoUrl": video_url,
        "thumbnailUrl": thumb,
        "targetMuscles": ex.target_muscles or [],
        "targetReps": ex.target_reps,
        "targetSets": ex.target_sets,
        "targetDurationSeconds": ex.target_duration_seconds,
        "difficulty": ex.difficulty,
        "postureGuidelines": ex.posture_guidelines or [],
        "commonMistakes": ex.common_mistakes or [],
        "correctionPrompts": ex.correction_prompts or [],
        "assignedDoctorName": assigned_doctor_name,
    }


# ---------------------------------------------------------------------------
# Prescriptions
# ---------------------------------------------------------------------------

def prescription_payload(
    rx: Prescription,
    *,
    patient_name: str | None = None,
    doctor_name: str | None = None,
    condition_name: str | None = None,
    exercise_names: dict[uuid.UUID, str] | None = None,
) -> dict[str, Any]:
    """Frontend `Prescription` (first exercise flattened) + full exerciseList."""
    exercise_names = exercise_names or {}
    first = rx.exercises[0] if rx.exercises else None
    exercise_list = [
        {
            "exerciseId": _sid(pe.exercise_id),
            "exerciseTitle": exercise_names.get(pe.exercise_id)
            or (pe.exercise.title if pe.exercise else None),
            "targetReps": pe.target_reps,
            "targetSets": pe.target_sets,
            "orderIndex": pe.order_index,
            "doctorNotes": pe.doctor_notes,
        }
        for pe in rx.exercises
    ]
    return {
        "id": _sid(rx.id),
        "patientId": _sid(rx.patient_id),
        "patientName": patient_name,
        "doctorId": _sid(rx.doctor_id),
        "doctorName": doctor_name,
        "conditionId": _sid(rx.condition_id),
        "conditionName": condition_name,
        # Flattened single-exercise view for the existing frontend interface:
        "exerciseId": _sid(first.exercise_id) if first else None,
        "exerciseTitle": exercise_names.get(first.exercise_id)
        if first
        else (first.exercise.title if first and first.exercise else None),
        "targetReps": first.target_reps if first else 0,
        "targetSets": first.target_sets if first else 0,
        "exerciseList": exercise_list,
        "frequencyPerWeek": rx.frequency_per_week,
        "durationWeeks": rx.duration_weeks,
        "startDate": iso_date(rx.start_date),
        "endDate": iso_date(rx.end_date),
        "doctorNotes": rx.notes or "",
        "status": rx.status,
        "createdAt": iso(rx.created_at),
    }


# ---------------------------------------------------------------------------
# Sessions
# ---------------------------------------------------------------------------

def session_payload(
    sess: ExerciseSession,
    *,
    patient_name: str | None = None,
    exercise_title: str | None = None,
) -> dict[str, Any]:
    title = exercise_title
    if not title:
        title = sess.exercise.title if sess.exercise else None
    return {
        "id": _sid(sess.id),
        "userId": _sid(sess.patient_id),
        "patientName": patient_name,
        "exerciseId": _sid(sess.exercise_id),
        "exerciseTitle": title,
        "repsCompleted": sess.reps_completed,
        "repsTarget": sess.reps_target,
        "accuracyScore": sess.accuracy_score,
        "durationSeconds": sess.duration_seconds,
        "postureStabilityScore": sess.posture_stability_score,
        "rangeOfMotionMin": sess.range_of_motion_min,
        "rangeOfMotionMax": sess.range_of_motion_max,
        "feedbackEvents": sess.feedback_events or [],
        "timestamp": iso(sess.started_at),
        "status": sess.status,
        "startedAt": iso(sess.started_at),
        "endedAt": iso(sess.ended_at),
        "prescriptionId": _sid(sess.prescription_id),
    }


# ---------------------------------------------------------------------------
# Reports
# ---------------------------------------------------------------------------

def report_payload(
    report: ProgressReport,
    *,
    patient_name: str | None = None,
    doctor_name: str | None = None,
    exercise_title: str | None = None,
) -> dict[str, Any]:
    doctor_notes = None
    if report.feedback:
        doctor_notes = report.feedback[-1].notes
    summary = report.summary or {}
    return {
        "id": _sid(report.id),
        "sessionId": _sid(report.session_id),
        "patientId": _sid(report.patient_id),
        "patientName": patient_name,
        "doctorId": _sid(report.doctor_id),
        "doctorName": doctor_name,
        "exerciseTitle": exercise_title,
        "date": iso(report.created_at),
        "durationMinutes": round(report.duration_seconds / 60, 1),
        "repsCompleted": report.reps_completed,
        "postureAccuracyAvg": report.posture_accuracy,
        "romAchievementPercent": summary.get("rom_achievement_percent"),
        "correctReps": report.correct_reps,
        "incorrectReps": report.incorrect_reps,
        "doctorNotes": doctor_notes,
        "aiInsights": report.ai_insights or [],
        "therapistSignOff": report.therapist_sign_off,
        "version": report.version,
        "createdAt": iso(report.created_at),
    }


# ---------------------------------------------------------------------------
# Appointments
# ---------------------------------------------------------------------------

def appointment_payload(
    appt: Appointment,
    *,
    patient_name: str | None = None,
    doctor_name: str | None = None,
) -> dict[str, Any]:
    return {
        "id": _sid(appt.id),
        "patientId": _sid(appt.patient_id),
        "patientName": patient_name,
        "doctorId": _sid(appt.doctor_id),
        "doctorName": doctor_name,
        "dateTime": iso(appt.date_time),
        "type": appt.type,
        "status": appt.status,
        "meetingUrl": appt.meeting_url,
        "notes": appt.notes,
    }


# ---------------------------------------------------------------------------
# Notifications
# ---------------------------------------------------------------------------

def notification_payload(note) -> dict[str, Any]:
    return {
        "id": _sid(note.id),
        "type": note.type,
        "title": note.title,
        "body": note.body,
        "data": note.data or {},
        "isRead": note.is_read,
        "readAt": iso(note.read_at),
        "createdAt": iso(note.created_at),
    }
