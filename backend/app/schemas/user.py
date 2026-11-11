"""DTO builders — exact camelCase shapes the frontend consumes."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from app.database.base import ensure_utc
from app.models import DoctorProfile, PatientProfile, User


def iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    return ensure_utc(value).isoformat()


def user_payload(user: User) -> dict[str, Any]:
    return {
        "id": str(user.id),
        "email": user.email,
        "fullName": user.full_name,
        "role": user.role,
        "phone": user.phone,
        "avatarUrl": user.avatar_url,
        "createdAt": iso(user.created_at) or "",
        "isVerified": user.is_verified,
    }


def doctor_payload(
    user: User,
    profile: DoctorProfile | None = None,
    *,
    active_patients_count: int = 0,
) -> dict[str, Any]:
    payload = user_payload(user)
    payload.update(
        {
            "qualification": getattr(profile, "qualification", None) or "",
            "registrationNumber": getattr(profile, "registration_number", None) or "",
            "specialization": getattr(profile, "specialization", None) or "",
            "experienceYears": getattr(profile, "experience_years", 0) or 0,
            "clinicName": getattr(profile, "clinic_name", None) or "",
            "activePatientsCount": active_patients_count,
            "verificationStatus": getattr(profile, "verification_status", "pending"),
            "verificationNotes": getattr(profile, "verification_notes", None),
            "verifiedAt": iso(getattr(profile, "verified_at", None)),
        }
    )
    return payload


def patient_payload(
    user: User,
    profile: PatientProfile | None = None,
    *,
    assigned_doctor_id: uuid.UUID | str | None = None,
    assigned_doctor_name: str | None = None,
    assigned_condition_id: uuid.UUID | str | None = None,
    primary_condition: str | None = None,
    recovery_milestone_percent: float | None = None,
    emergency_contact_override: str | None = None,
) -> dict[str, Any]:
    payload = user_payload(user)
    emergency = emergency_contact_override or getattr(profile, "emergency_contact", None)
    payload.update(
        {
            "age": getattr(profile, "age", None) or 0,
            "gender": getattr(profile, "gender", None),
            "emergencyContact": emergency or "",
            "assignedDoctorId": str(assigned_doctor_id) if assigned_doctor_id else None,
            "assignedDoctorName": assigned_doctor_name,
            "assignedConditionId": (
                str(assigned_condition_id) if assigned_condition_id else None
            ),
            "primaryCondition": primary_condition,
            "medicalHistoryNotes": getattr(profile, "medical_history_notes", None),
            "treatmentStartDate": iso(getattr(profile, "treatment_start_date", None)),
            "recoveryMilestonePercent": (
                round(recovery_milestone_percent, 1)
                if recovery_milestone_percent is not None
                else None
            ),
        }
    )
    return payload
