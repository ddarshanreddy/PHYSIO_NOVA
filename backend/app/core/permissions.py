"""Role and object-level authorization helpers (RBAC + record access)."""

from __future__ import annotations

import uuid
from collections.abc import Awaitable, Callable
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import CurrentUser
from app.core.exceptions import ForbiddenError
from app.models import DoctorPatientAssignment, User


def require_roles(*roles: str) -> Callable[..., Awaitable[User]]:
    """Dependency factory: current user must hold one of `roles` (DB-backed)."""

    async def _dep(user: CurrentUser) -> User:
        if user.role not in roles:
            raise ForbiddenError("Insufficient permissions")
        return user

    _dep.__name__ = "require_" + "_or_".join(roles)
    return _dep


async def require_verified_doctor(user: CurrentUser) -> User:
    """Doctors must be license-verified (approved) before touching doctor APIs."""
    if user.role != "doctor":
        raise ForbiddenError("Doctor role required")
    if not user.is_verified:
        raise ForbiddenError(
            "Doctor account pending verification", code="doctor_not_verified"
        )
    return user


async def has_assignment(db: AsyncSession, doctor_id: uuid.UUID, patient_id: uuid.UUID) -> bool:
    stmt = (
        select(DoctorPatientAssignment.id)
        .where(
            DoctorPatientAssignment.doctor_id == doctor_id,
            DoctorPatientAssignment.patient_id == patient_id,
            DoctorPatientAssignment.is_active.is_(True),
        )
        .limit(1)
    )
    return (await db.scalar(stmt)) is not None


async def ensure_can_access_patient(
    db: AsyncSession, user: User, patient_id: uuid.UUID
) -> None:
    """Allow: the patient themselves, their assigned doctor, or an admin."""
    if user.role == "admin":
        return
    if user.id == patient_id:
        return
    if user.role == "doctor" and await has_assignment(db, user.id, patient_id):
        return
    raise ForbiddenError("You are not authorized for this patient's data")


async def ensure_is_patient(user: User, patient_id: uuid.UUID) -> None:
    """Strict self-or-admin check (e.g. patient profile editing)."""
    if user.role == "admin":
        return
    if user.role == "patient" and user.id == patient_id:
        return
    raise ForbiddenError("You are not authorized for this resource")


def parse_uuid(value: str, *, what: str = "id") -> uuid.UUID:
    try:
        return uuid.UUID(value)
    except (ValueError, AttributeError, TypeError):
        from app.core.exceptions import NotFoundError

        raise NotFoundError(f"Invalid {what}") from None
