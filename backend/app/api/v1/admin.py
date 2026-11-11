"""Admin endpoints — /api/v1/admin/* (contract addition, documented)."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import func, select

from app.core.dependencies import CurrentUser, DbSession, PaginationDep
from app.core.exceptions import ForbiddenError, NotFoundError
from app.database.base import ensure_utc, utcnow
from app.models import (
    ROLE_ADMIN,
    ROLE_DOCTOR,
    ROLE_PATIENT,
    VERIFY_APPROVED,
    VERIFY_PENDING,
    VERIFY_REJECTED,
    DoctorProfile,
    ExerciseSession,
    User,
)
from app.schemas.auth import CamelModel
from app.schemas.common import ok
from app.schemas.user import doctor_payload, user_payload
from app.services import audit as audit_service
from app.services.notification import TYPE_DOCTOR_VERIFICATION, notify

router = APIRouter(prefix="/admin", tags=["admin"])


async def _require_admin(user: CurrentUser) -> User:
    if user.role != ROLE_ADMIN:
        raise ForbiddenError("Administrator role required")
    return user


AdminUser = Annotated[User, Depends(_require_admin)]


class VerifyDoctorRequest(CamelModel):
    approved: bool
    notes: str | None = None


@router.get("/system-status")
async def system_status(admin: AdminUser, db: DbSession):
    """Live platform counters for the SystemStatus dashboard widget."""

    async def _count(stmt) -> int:
        return int(await db.scalar(stmt) or 0)

    base = select(func.count()).select_from(User).where(User.deleted_at.is_(None))
    total_users = await _count(base)
    total_doctors = await _count(base.where(User.role == ROLE_DOCTOR))
    total_patients = await _count(base.where(User.role == ROLE_PATIENT))
    pending = await _count(
        select(func.count())
        .select_from(DoctorProfile)
        .where(DoctorProfile.verification_status == VERIFY_PENDING)
    )
    day_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    active_today = await _count(
        select(func.count())
        .select_from(ExerciseSession)
        .where(ExerciseSession.started_at >= day_start)
    )

    db_status = "Connected"
    try:
        from sqlalchemy import text

        await db.execute(text("SELECT 1"))
    except Exception:
        db_status = "Disconnected"

    return ok(
        {
            "apiStatus": "Healthy" if db_status == "Connected" else "Degraded",
            "databaseStatus": db_status,
            # AI engine integration is phase-gated: reported as standby until
            # the inference service is deployed alongside this API.
            "aiInferenceEngine": "Standby",
            "totalUsers": total_users,
            "totalDoctors": total_doctors,
            "totalPatients": total_patients,
            "pendingDoctorVerifications": pending,
            "activeSessionsToday": active_today,
        }
    )


@router.get("/users")
async def list_users(
    admin: AdminUser,
    db: DbSession,
    page: PaginationDep,
    q: str | None = None,
    role: str | None = None,
):
    """Paginated directory of all accounts (admin only)."""
    stmt = select(User).where(User.deleted_at.is_(None))
    count_stmt = select(func.count()).select_from(User).where(User.deleted_at.is_(None))
    if q:
        like = f"%{q.strip().lower()}%"
        stmt = stmt.where(
            func.lower(User.email).like(like) | func.lower(User.full_name).like(like)
        )
        count_stmt = count_stmt.where(
            func.lower(User.email).like(like) | func.lower(User.full_name).like(like)
        )
    if role:
        stmt = stmt.where(User.role == role)
        count_stmt = count_stmt.where(User.role == role)

    total = int(await db.scalar(count_stmt) or 0)
    users = (
        (await db.scalars(stmt.order_by(User.created_at.desc()).offset(page.offset).limit(page.limit)))
        .all()
    )
    items = []
    for u in users:
        payload = user_payload(u)
        payload["status"] = u.status
        if u.role == ROLE_DOCTOR:
            prof = await db.scalar(
                select(DoctorProfile).where(DoctorProfile.user_id == u.id)
            )
            payload["verificationStatus"] = (
                prof.verification_status if prof else VERIFY_PENDING
            )
        items.append(payload)
    return ok(page.envelope(items, total))


@router.get("/doctors/pending")
async def pending_doctors(admin: AdminUser, db: DbSession, page: PaginationDep):
    """Queue of doctor accounts awaiting license verification."""
    stmt = (
        select(User)
        .join(DoctorProfile, DoctorProfile.user_id == User.id)
        .where(
            DoctorProfile.verification_status == VERIFY_PENDING,
            User.deleted_at.is_(None),
        )
    )
    count_stmt = (
        select(func.count())
        .select_from(User)
        .join(DoctorProfile, DoctorProfile.user_id == User.id)
        .where(
            DoctorProfile.verification_status == VERIFY_PENDING,
            User.deleted_at.is_(None),
        )
    )
    total = int(await db.scalar(count_stmt) or 0)
    users = (
        await db.scalars(stmt.order_by(User.created_at.asc()).offset(page.offset).limit(page.limit))
    ).all()
    items = []
    for u in users:
        prof = await db.scalar(select(DoctorProfile).where(DoctorProfile.user_id == u.id))
        items.append(doctor_payload(u, prof))
    return ok(page.envelope(items, total))


@router.post("/doctors/{doctor_id}/verify")
async def verify_doctor(
    doctor_id: str,
    data: VerifyDoctorRequest,
    admin: AdminUser,
    db: DbSession,
):
    """Approve or reject a doctor's license (RBAC gate for all doctor APIs)."""
    try:
        uid = uuid.UUID(doctor_id)
    except ValueError:
        raise NotFoundError("Doctor not found")

    user = await db.scalar(
        select(User).where(
            User.id == uid, User.role == ROLE_DOCTOR, User.deleted_at.is_(None)
        )
    )
    if user is None:
        raise NotFoundError("Doctor not found")
    profile = await db.scalar(
        select(DoctorProfile).where(DoctorProfile.user_id == uid)
    )
    if profile is None:
        raise NotFoundError("Doctor profile not found")

    if data.approved:
        profile.verification_status = VERIFY_APPROVED
        user.is_verified = True
        message = f"Doctor account {user.full_name} approved"
    else:
        profile.verification_status = VERIFY_REJECTED
        user.is_verified = False
        message = f"Doctor account {user.full_name} rejected"
    profile.verification_notes = data.notes
    profile.verified_at = utcnow()
    profile.verified_by_id = admin.id

    await audit_service.record_audit(
        db,
        action="doctor_verify_approved" if data.approved else "doctor_verify_rejected",
        actor_id=admin.id,
        resource_type="doctor",
        resource_id=str(uid),
        details={"registration_number": profile.registration_number},
    )
    await notify(
        db,
        user_id=uid,
        type=TYPE_DOCTOR_VERIFICATION,
        title="Account verification update",
        body=message,
        data={"approved": data.approved},
    )
    return ok({"success": True, "message": message})
