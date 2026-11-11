"""Sessions, telemetry, reports, appointments, notifications and audit models."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import GUID, Base, TimestampMixin, UUIDPkMixin, utcnow

# Session lifecycle
SESSION_IN_PROGRESS = "in_progress"
SESSION_PAUSED = "paused"
SESSION_COMPLETED = "completed"
SESSION_INTERRUPTED = "interrupted"


class ExerciseSession(Base, UUIDPkMixin, TimestampMixin):
    __tablename__ = "exercise_sessions"
    __table_args__ = (Index("ix_sessions_patient_started", "patient_id", "started_at"),)

    patient_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    exercise_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("exercises.id", ondelete="RESTRICT"), nullable=False
    )
    prescription_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("prescriptions.id", ondelete="SET NULL"), nullable=True
    )
    status: Mapped[str] = mapped_column(String(20), default=SESSION_IN_PROGRESS, nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    duration_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    reps_completed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    reps_target: Mapped[int | None] = mapped_column(Integer, nullable=True)
    accuracy_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    posture_stability_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    range_of_motion_min: Mapped[float | None] = mapped_column(Float, nullable=True)
    range_of_motion_max: Mapped[float | None] = mapped_column(Float, nullable=True)
    feedback_events: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    exercise: Mapped["Exercise"] = relationship(lazy="selectin")  # noqa: F821
    session_exercises: Mapped[list["SessionExercise"]] = relationship(
        back_populates="session", cascade="all, delete-orphan", lazy="selectin"
    )
    posture_events: Mapped[list["PostureDetectionEvent"]] = relationship(
        back_populates="session", cascade="all, delete-orphan"
    )


class SessionExercise(Base, UUIDPkMixin, TimestampMixin):
    """One exercise performed within a multi-exercise session."""

    __tablename__ = "session_exercises"
    __table_args__ = (Index("ix_session_exercises_session", "session_id"),)

    session_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("exercise_sessions.id", ondelete="CASCADE"), nullable=False
    )
    exercise_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("exercises.id", ondelete="RESTRICT"), nullable=False
    )
    prescription_exercise_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("prescription_exercises.id", ondelete="SET NULL"), nullable=True
    )
    order_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    reps_completed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    target_reps: Mapped[int | None] = mapped_column(Integer, nullable=True)
    accuracy_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    duration_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default=SESSION_IN_PROGRESS, nullable=False)

    session: Mapped[ExerciseSession] = relationship(back_populates="session_exercises")
    exercise: Mapped["Exercise"] = relationship(lazy="selectin")  # noqa: F821


class PostureDetectionEvent(Base, UUIDPkMixin):
    """Structured posture telemetry event — no raw video is ever stored."""

    __tablename__ = "posture_detection_events"
    __table_args__ = (Index("ix_posture_events_session", "session_id", "created_at"),)

    session_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("exercise_sessions.id", ondelete="CASCADE"), nullable=False
    )
    exercise_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("exercises.id", ondelete="SET NULL"), nullable=True
    )
    event_type: Mapped[str] = mapped_column(String(40), nullable=False)  # deviation | ok | alert
    severity: Mapped[str | None] = mapped_column(String(20), nullable=True)  # low|medium|high
    joint: Mapped[str | None] = mapped_column(String(60), nullable=True)
    rep_index: Mapped[int | None] = mapped_column(Integer, nullable=True)
    details: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    session: Mapped[ExerciseSession] = relationship(back_populates="posture_events")


class ProgressReport(Base, UUIDPkMixin):
    """Immutable per-session report. Amendments go to DoctorFeedback/versioning."""

    __tablename__ = "progress_reports"
    __table_args__ = (Index("ix_reports_patient_created", "patient_id", "created_at"),)

    session_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("exercise_sessions.id", ondelete="CASCADE"),
        unique=True, nullable=False
    )
    patient_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    doctor_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    duration_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    reps_completed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    correct_reps: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    incorrect_reps: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    # NULL when no valid posture measurements exist — never invented.
    posture_accuracy: Mapped[float | None] = mapped_column(Float, nullable=True)
    summary: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    ai_insights: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    therapist_sign_off: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    signed_off_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    session: Mapped[ExerciseSession] = relationship(lazy="selectin")
    feedback: Mapped[list["DoctorFeedback"]] = relationship(
        back_populates="report", cascade="all, delete-orphan", lazy="selectin"
    )


class DoctorFeedback(Base, UUIDPkMixin, TimestampMixin):
    """Append-only therapist review attached to an immutable report."""

    __tablename__ = "doctor_feedback"

    report_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("progress_reports.id", ondelete="CASCADE"), nullable=False, index=True
    )
    doctor_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    notes: Mapped[str] = mapped_column(Text, nullable=False)

    report: Mapped[ProgressReport] = relationship(back_populates="feedback")


class DoctorReview(Base, UUIDPkMixin, TimestampMixin):
    """Doctor's periodic patient assessment (prescription/progress review)."""

    __tablename__ = "doctor_reviews"
    __table_args__ = (Index("ix_doctor_reviews_patient", "patient_id", "reviewed_at"),)

    doctor_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    patient_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    prescription_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("prescriptions.id", ondelete="SET NULL"), nullable=True
    )
    review_notes: Mapped[str] = mapped_column(Text, nullable=False)
    recommendations: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class Appointment(Base, UUIDPkMixin, TimestampMixin):
    __tablename__ = "appointments"
    __table_args__ = (
        Index("ix_appointments_doctor_time", "doctor_id", "date_time"),
        Index("ix_appointments_patient_time", "patient_id", "date_time"),
    )

    patient_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    doctor_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    date_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    type: Mapped[str] = mapped_column(String(40), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="Scheduled", nullable=False)
    meeting_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )


class Notification(Base, UUIDPkMixin):
    __tablename__ = "notifications"
    __table_args__ = (Index("ix_notifications_user_read", "user_id", "is_read", "created_at"),)

    user_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    type: Mapped[str] = mapped_column(String(50), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    body: Mapped[str | None] = mapped_column(Text, nullable=True)
    data: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)


class AuditLog(Base, UUIDPkMixin):
    """Security/audit trail. Contains no clinical payload beyond references."""

    __tablename__ = "audit_logs"
    __table_args__ = (Index("ix_audit_action_created", "action", "created_at"),)

    actor_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    action: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    resource_type: Mapped[str | None] = mapped_column(String(80), nullable=True)
    resource_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(60), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(400), nullable=True)
    details: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class AIAnalysisRecord(Base, UUIDPkMixin):
    """Persisted AI analysis result (metadata + output only, never raw frames)."""

    __tablename__ = "ai_analysis_records"
    __table_args__ = (Index("ix_ai_records_patient", "patient_id", "created_at"),)

    session_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("exercise_sessions.id", ondelete="SET NULL"), nullable=True
    )
    patient_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    model_version: Mapped[str] = mapped_column(String(60), nullable=False)
    input_meta: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    output: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
