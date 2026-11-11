"""Clinical catalog and prescription models."""

from __future__ import annotations

import uuid
from datetime import date

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import GUID, Base, SoftDeleteMixin, TimestampMixin, UUIDPkMixin, utcnow

# Prescription status (matches frontend Prescription.status union)
PRESCRIPTION_ACTIVE = "Active"
PRESCRIPTION_COMPLETED = "Completed"
PRESCRIPTION_PAUSED = "Paused"


class Condition(Base, UUIDPkMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "conditions"

    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    sub_category: Mapped[str | None] = mapped_column(String(255), nullable=True)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    body_region: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    # Catalog default only. NEVER auto-prescribed: a doctor must create an
    # explicit Prescription for it to reach a patient.
    recommended_exercise_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("exercises.id", ondelete="SET NULL"), nullable=True
    )
    exercise_instructions: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    safety_precautions: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    contraindications: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    rehab_goals: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    recommended_exercise: Mapped["Exercise | None"] = relationship(
        foreign_keys=[recommended_exercise_id], lazy="selectin"
    )


class Exercise(Base, UUIDPkMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "exercises"
    __table_args__ = (Index("ix_exercises_condition_region", "condition_id", "body_region"),)

    title: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    condition_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("conditions.id", ondelete="SET NULL"), nullable=True
    )
    body_region: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    video_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    thumbnail_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    target_muscles: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    target_reps: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    target_sets: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    target_duration_seconds: Mapped[int] = mapped_column(Integer, default=180, nullable=False)
    difficulty: Mapped[str] = mapped_column(String(20), default="Beginner", nullable=False)
    posture_guidelines: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    common_mistakes: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    correction_prompts: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    created_by_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    condition: Mapped[Condition | None] = relationship(
        foreign_keys="Exercise.condition_id", lazy="selectin"
    )
    videos: Mapped[list["ExerciseVideo"]] = relationship(
        back_populates="exercise", cascade="all, delete-orphan", lazy="selectin"
    )


class ExerciseVideo(Base, UUIDPkMixin, TimestampMixin):
    __tablename__ = "exercise_videos"

    exercise_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("exercises.id", ondelete="CASCADE"), nullable=False, index=True
    )
    storage_key: Mapped[str] = mapped_column(String(512), nullable=False)
    download_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    duration_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    uploaded_by_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    exercise: Mapped[Exercise] = relationship(back_populates="videos")


class DoctorPatientAssignment(Base, UUIDPkMixin, TimestampMixin):
    __tablename__ = "doctor_patient_assignments"
    __table_args__ = (
        Index("ix_assignments_doctor_active", "doctor_id", "is_active"),
        Index("ix_assignments_patient_active", "patient_id", "is_active"),
    )

    doctor_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    patient_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    condition_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("conditions.id", ondelete="SET NULL"), nullable=True
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class Prescription(Base, UUIDPkMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "prescriptions"
    __table_args__ = (Index("ix_prescriptions_patient_status", "patient_id", "status"),)

    patient_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    doctor_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    condition_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("conditions.id", ondelete="SET NULL"), nullable=True
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    frequency_per_week: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    duration_weeks: Mapped[int] = mapped_column(Integer, default=4, nullable=False)
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default=PRESCRIPTION_ACTIVE, nullable=False)

    exercises: Mapped[list["PrescriptionExercise"]] = relationship(
        back_populates="prescription",
        cascade="all, delete-orphan",
        order_by="PrescriptionExercise.order_index",
        lazy="selectin",
    )


class PrescriptionExercise(Base, UUIDPkMixin, TimestampMixin):
    __tablename__ = "prescription_exercises"
    __table_args__ = (Index("ix_prescription_exercises_order", "prescription_id", "order_index"),)

    prescription_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("prescriptions.id", ondelete="CASCADE"), nullable=False
    )
    exercise_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("exercises.id", ondelete="CASCADE"), nullable=False
    )
    target_reps: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    target_sets: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    doctor_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    prescription: Mapped[Prescription] = relationship(back_populates="exercises")
    exercise: Mapped[Exercise] = relationship(lazy="selectin")
