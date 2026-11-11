"""In-app notification creation (persisted; surfaced via REST + WebSocket)."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Notification

# Notification types (mirrored by the frontend when live-wired)
TYPE_PRESCRIPTION_ASSIGNED = "exercise_plan_assigned"
TYPE_SESSION_COMPLETED = "session_completed"
TYPE_NEW_REPORT = "new_report_available"
TYPE_DOCTOR_FEEDBACK = "doctor_feedback"
TYPE_APPOINTMENT_SCHEDULED = "appointment_scheduled"
TYPE_APPOINTMENT_UPDATED = "appointment_updated"
TYPE_DOCTOR_VERIFICATION = "doctor_verification_status"


async def notify(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    type: str,
    title: str,
    body: str | None = None,
    data: dict[str, Any] | None = None,
) -> Notification:
    """Create a notification row (no push delivery; clients poll /notifications)."""
    note = Notification(
        user_id=user_id, type=type, title=title, body=body, data=data or {}
    )
    db.add(note)
    await db.flush()
    return note
