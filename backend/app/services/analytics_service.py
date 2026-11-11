"""Analytics computations (DoctorAnalytics / PatientAnalytics shapes).

All values derive from persisted session data — no fabricated metrics.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    Appointment,
    Condition,
    DoctorPatientAssignment,
    ExerciseSession,
    Prescription,
    ProgressReport,
    User,
)

DAY_LABELS = lambda d: d.strftime("%a")  # noqa: E731


async def _sessions_between(
    db: AsyncSession, patient_ids: list[uuid.UUID], start: datetime, end: datetime
) -> list[ExerciseSession]:
    if not patient_ids:
        return []
    stmt = (
        select(ExerciseSession)
        .where(
            ExerciseSession.patient_id.in_(patient_ids),
            ExerciseSession.started_at >= start,
            ExerciseSession.started_at < end,
        )
        .order_by(ExerciseSession.started_at.asc())
    )
    return list((await db.scalars(stmt)).all())


async def patient_analytics(
    db: AsyncSession,
    patient_id: uuid.UUID,
    *,
    start: datetime | None = None,
    end: datetime | None = None,
) -> dict[str, Any]:
    """PatientAnalytics for the patient (or a bounded window for rollups)."""
    now = datetime.now(timezone.utc)
    end = end or now
    start = start or (now - timedelta(days=28))

    sessions = await _sessions_between(db, [patient_id], start, end)
    completed = [s for s in sessions if s.status == "completed"]

    # Daily streak (consecutive days with a completed session, ending today/yesterday)
    days_with_sessions = {ensure_date(s.started_at) for s in completed}
    streak = 0
    cursor = now.date()
    if cursor not in days_with_sessions:
        cursor -= timedelta(days=1)
    while cursor in days_with_sessions:
        streak += 1
        cursor -= timedelta(days=1)

    total_sessions = len(completed)
    total_seconds = sum(s.duration_seconds for s in completed)
    accuracies = [s.accuracy_score for s in completed if s.accuracy_score is not None]
    avg_accuracy = round(sum(accuracies) / len(accuracies), 1) if accuracies else 0.0

    # Recovery: average target completion over the window's completed sessions.
    ratios = []
    for s in completed:
        if s.reps_target and s.reps_target > 0:
            ratios.append(min(s.reps_completed / s.reps_target, 1.0))
        elif s.reps_completed > 0:
            ratios.append(1.0)
    recovery = round(100.0 * sum(ratios) / len(ratios), 1) if ratios else 0.0

    # Weekly progress: last 7 days
    week_start = (now - timedelta(days=6)).date()
    weekly: dict[date, dict[str, int]] = {
        week_start + timedelta(days=i): {"reps": 0, "target": 0} for i in range(7)
    }
    for s in sessions:
        d = ensure_date(s.started_at)
        if d in weekly:
            weekly[d]["reps"] += s.reps_completed
            weekly[d]["target"] += s.reps_target or 0
    weekly_progress = [
        {
            "day": DAY_LABELS(d),
            "repsCompleted": v["reps"],
            "targetReps": v["target"],
        }
        for d, v in sorted(weekly.items())
    ]

    # Accuracy history: recent completed sessions (chronological)
    recent = completed[-10:]
    accuracy_history = [
        {"session": str(i + 1), "accuracy": s.accuracy_score}
        for i, s in enumerate(recent)
        if s.accuracy_score is not None
    ]

    # ROM history: measured angles only. normalRange is returned as null until
    # joint-specific reference ranges are configured (phase 2) — never invented.
    rom_history = [
        {
            "date": ensure_date(s.started_at).isoformat(),
            "angleAchieved": s.range_of_motion_max,
            "normalRange": None,
        }
        for s in recent
        if s.range_of_motion_max is not None
    ]

    return {
        "dailyStreak": streak,
        "totalSessionsCompleted": total_sessions,
        "totalTimeMinutes": round(total_seconds / 60, 1),
        "averageAccuracy": avg_accuracy,
        "recoveryProgressPercent": recovery,
        "weeklyProgress": weekly_progress,
        "accuracyHistory": accuracy_history,
        "romHistory": rom_history,
    }


async def doctor_analytics(db: AsyncSession, doctor_id: uuid.UUID) -> dict[str, Any]:
    """DoctorAnalytics KPIs for the doctor dashboard."""
    now = datetime.now(timezone.utc)
    week_ago = now - timedelta(days=7)
    day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

    assignments = list(
        (
            await db.scalars(
                select(DoctorPatientAssignment).where(
                    DoctorPatientAssignment.doctor_id == doctor_id,
                    DoctorPatientAssignment.is_active.is_(True),
                )
            )
        ).all()
    )
    patient_ids = [a.patient_id for a in assignments]
    total_patients = len(patient_ids)

    active_patients = 0
    if patient_ids:
        recent = await db.scalar(
            select(func.count(func.distinct(ExerciseSession.patient_id))).where(
                ExerciseSession.patient_id.in_(patient_ids),
                ExerciseSession.started_at >= week_ago,
            )
        )
        active_patients = int(recent or 0)

    patients_exercising_now = 0
    if patient_ids:
        patients_exercising_now = int(
            await db.scalar(
                select(func.count(func.distinct(ExerciseSession.patient_id))).where(
                    ExerciseSession.patient_id.in_(patient_ids),
                    ExerciseSession.status == "in_progress",
                )
            )
            or 0
        )

    pending_reports = 0
    if patient_ids:
        pending_reports = int(
            await db.scalar(
                select(func.count()).select_from(ProgressReport).where(
                    ProgressReport.patient_id.in_(patient_ids),
                    ProgressReport.therapist_sign_off.is_(False),
                )
            )
            or 0
        )

    upcoming_appointments = 0
    if patient_ids:
        upcoming_appointments = int(
            await db.scalar(
                select(func.count()).select_from(Appointment).where(
                    Appointment.doctor_id == doctor_id,
                    Appointment.status == "Scheduled",
                    Appointment.date_time >= now,
                )
            )
            or 0
        )

    # Weekly adherence: active-prescription patients with >=1 completed session
    # in the last 7 days / active-prescription patients (0 when none).
    adherence = 0.0
    if patient_ids:
        rx_patients = set(
            (
                await db.scalars(
                    select(Prescription.patient_id).where(
                        Prescription.patient_id.in_(patient_ids),
                        Prescription.status == "Active",
                        Prescription.deleted_at.is_(None),
                    )
                )
            ).all()
        )
        if rx_patients:
            exercising = set(
                (
                    await db.scalars(
                        select(func.distinct(ExerciseSession.patient_id)).where(
                            ExerciseSession.patient_id.in_(list(rx_patients)),
                            ExerciseSession.status == "completed",
                            ExerciseSession.started_at >= week_ago,
                        )
                    )
                ).all()
            )
            adherence = round(100.0 * len(exercising) / len(rx_patients), 1)

    week_sessions = await _sessions_between(db, patient_ids, week_ago, now) if patient_ids else []
    week_accs = [
        s.accuracy_score for s in week_sessions if s.accuracy_score is not None
    ]
    avg_posture = round(sum(week_accs) / len(week_accs), 1) if week_accs else 0.0

    # Completion trend: last 7 days
    trend_days = [(now - timedelta(days=6 - i)).date() for i in range(7)]
    by_day: dict[date, list[ExerciseSession]] = {d: [] for d in trend_days}
    for s in week_sessions:
        d = ensure_date(s.started_at)
        if d in by_day:
            by_day[d].append(s)
    completion_trend = []
    for d in trend_days:
        rows = [s for s in by_day[d] if s.status == "completed"]
        accs = [s.accuracy_score for s in rows if s.accuracy_score is not None]
        completion_trend.append(
            {
                "day": DAY_LABELS(d),
                "sessions": len(rows),
                "avgAccuracy": round(sum(accs) / len(accs), 1) if accs else 0.0,
            }
        )

    # Condition distribution across assigned patients
    condition_distribution: list[dict[str, Any]] = []
    if assignments:
        counts: dict[str, int] = {}
        cond_ids = [a.condition_id for a in assignments if a.condition_id]
        names: dict[uuid.UUID, str] = {}
        if cond_ids:
            rows = (
                await db.execute(
                    select(Condition.id, Condition.name).where(Condition.id.in_(cond_ids))
                )
            ).all()
            names = {r[0]: r[1] for r in rows}
        for a in assignments:
            label = names.get(a.condition_id, "Unassigned") if a.condition_id else "Unassigned"
            counts[label] = counts.get(label, 0) + 1
        condition_distribution = [
            {"name": name, "count": count}
            for name, count in sorted(counts.items(), key=lambda kv: -kv[1])
        ]

    return {
        "totalPatients": total_patients,
        "activePatients": active_patients,
        "patientsExercisingNow": patients_exercising_now,
        "pendingReports": pending_reports,
        "upcomingAppointmentsCount": upcoming_appointments,
        "weeklyAdherenceRate": adherence,
        "averagePostureAccuracy": avg_posture,
        "completionTrend": completion_trend,
        "conditionDistribution": condition_distribution,
    }


def ensure_date(value: datetime | date) -> date:
    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc).date()
    return value
