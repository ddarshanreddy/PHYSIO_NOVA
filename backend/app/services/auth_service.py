"""Auth domain service: registration, login, session rotation, password reset."""

from __future__ import annotations

import uuid
from datetime import timedelta
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    UnauthorizedError,
    ValidationAppError,
)
from app.core.rate_limit import check_rate_limit, client_ip
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    new_opaque_secret,
    sha256_token,
    verify_password,
    TokenError,
)
from app.database.base import ensure_utc, utcnow
from app.models import (
    ROLE_DOCTOR,
    ROLE_PATIENT,
    STATUS_ACTIVE,
    VERIFY_APPROVED,
    DoctorProfile,
    PatientProfile,
    RefreshToken,
    PasswordResetToken,
    User,
)
from app.schemas.auth import (
    ForgotPasswordRequest,
    LoginRequest,
    RegisterDoctorRequest,
    RegisterPatientRequest,
    ResetPasswordRequest,
)
from app.services import audit as audit_service
from app.services.email import reset_link_for, send_password_reset_email

RESET_TTL_MINUTES = 30


# ---------------------------------------------------------------------------
# Rate limits (per client IP, in-process sliding window)
# ---------------------------------------------------------------------------

def limit_login(ip: str) -> None:
    check_rate_limit(("login", ip), limit=5, window_seconds=60)


def limit_register(ip: str) -> None:
    check_rate_limit(("register", ip), limit=10, window_seconds=3600)


def limit_forgot(ip: str) -> None:
    check_rate_limit(("forgot", ip), limit=3, window_seconds=900)


def limit_reset(ip: str) -> None:
    check_rate_limit(("reset", ip), limit=10, window_seconds=900)


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------

async def _email_taken(db: AsyncSession, email: str) -> bool:
    return (
        await db.scalar(select(User.id).where(User.email == email).limit(1))
    ) is not None


async def register_patient(
    db: AsyncSession,
    data: RegisterPatientRequest,
    *,
    ip: str | None = None,
    user_agent: str | None = None,
) -> User:
    if not data.disclaimer_accepted:
        raise ValidationAppError("You must accept the disclaimer to register")
    if await _email_taken(db, data.email):
        raise ConflictError("An account with this email already exists")

    user = User(
        email=data.email,
        password_hash=hash_password(data.password),
        full_name=data.full_name,
        role=ROLE_PATIENT,
        phone=data.phone,
        is_verified=True,  # patients are active immediately (contract)
        status=STATUS_ACTIVE,
    )
    db.add(user)
    await db.flush()
    db.add(
        PatientProfile(
            user_id=user.id,
            age=data.age,
            gender=data.gender,
            emergency_contact=data.emergency_contact,
            medical_history_notes=data.medical_history_notes,
            treatment_start_date=utcnow(),
        )
    )
    await audit_service.record_audit(
        db,
        action="register_patient",
        actor_id=user.id,
        resource_type="user",
        resource_id=str(user.id),
        ip_address=ip,
        user_agent=user_agent,
    )
    await db.flush()
    return user


async def register_doctor(
    db: AsyncSession,
    data: RegisterDoctorRequest,
    *,
    ip: str | None = None,
    user_agent: str | None = None,
) -> User:
    if not data.disclaimer_accepted:
        raise ValidationAppError("You must accept the disclaimer to register")
    if await _email_taken(db, data.email):
        raise ConflictError("An account with this email already exists")
    dup = await db.scalar(
        select(DoctorProfile.id)
        .where(DoctorProfile.registration_number == data.registration_number)
        .limit(1)
    )
    if dup:
        raise ConflictError("This registration number is already on file")

    user = User(
        email=data.email,
        password_hash=hash_password(data.password),
        full_name=data.full_name,
        role=ROLE_DOCTOR,
        phone=data.phone,
        is_verified=False,  # license verification required (contract)
        status=STATUS_ACTIVE,
    )
    db.add(user)
    await db.flush()
    db.add(
        DoctorProfile(
            user_id=user.id,
            qualification=data.qualification,
            registration_number=data.registration_number,
            specialization=data.specialization,
            experience_years=data.experience_years,
            clinic_name=data.clinic_name,
            verification_status="pending",
        )
    )
    await audit_service.record_audit(
        db,
        action="register_doctor",
        actor_id=user.id,
        resource_type="user",
        resource_id=str(user.id),
        ip_address=ip,
        user_agent=user_agent,
        details={"registration_number": data.registration_number},
    )
    await db.flush()
    return user


# ---------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------

async def authenticate(
    db: AsyncSession, data: LoginRequest, *, ip: str | None = None
) -> User:
    limit_login(ip or "unknown")
    user = await db.scalar(
        select(User).where(User.email == data.email, User.deleted_at.is_(None))
    )
    if user is None or not verify_password(data.password, user.password_hash):
        raise UnauthorizedError("Invalid email or password")

    if user.status != STATUS_ACTIVE:
        raise ForbiddenError("Account is suspended", code="account_suspended")

    if user.role == ROLE_DOCTOR:
        profile = await db.scalar(
            select(DoctorProfile).where(DoctorProfile.user_id == user.id)
        )
        if profile is None or profile.verification_status != VERIFY_APPROVED:
            # Contract: unverified doctors get 403 on login.
            raise ForbiddenError(
                "Doctor account pending verification by an administrator",
                code="doctor_not_verified",
            )

    user.last_login_at = utcnow()
    return user


# ---------------------------------------------------------------------------
# Session issuance + refresh rotation
# ---------------------------------------------------------------------------

async def issue_session(
    db: AsyncSession,
    user: User,
    *,
    ip: str | None = None,
    user_agent: str | None = None,
    family_id: str | None = None,
) -> dict[str, Any]:
    """Create access + refresh JWTs, persist the refresh session, audit login."""
    access_token, expires_in = create_access_token(
        user_id=str(user.id), role=user.role
    )
    refresh_token, meta = create_refresh_token(
        user_id=str(user.id), role=user.role, family_id=family_id
    )
    db.add(
        RefreshToken(
            user_id=user.id,
            jti=meta["jti"],
            family_id=meta["family_id"],
            expires_at=ensure_utc(meta["exp"]),
        )
    )
    await audit_service.record_audit(
        db,
        action="login",
        actor_id=user.id,
        resource_type="user",
        resource_id=str(user.id),
        ip_address=ip,
        user_agent=user_agent,
    )
    await db.flush()
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "expires_in": expires_in,
        "family_id": meta["family_id"],
    }


async def refresh_session(
    db: AsyncSession, refresh_token: str, *, ip: str | None = None
) -> dict[str, Any]:
    """Rotate the refresh token; reuse of a rotated token revokes the family."""
    try:
        claims = decode_token(refresh_token, expected_type="refresh")
    except TokenError as exc:
        raise UnauthorizedError("Invalid refresh token") from exc

    row = await db.scalar(
        select(RefreshToken).where(RefreshToken.jti == claims["jti"])
    )
    if row is None:
        raise UnauthorizedError("Invalid refresh token")

    if row.revoked_at is not None:
        # Reuse detection: a rotated token reappeared — kill the family.
        await db.execute(
            update(RefreshToken)
            .where(
                RefreshToken.family_id == row.family_id,
                RefreshToken.revoked_at.is_(None),
            )
            .values(revoked_at=utcnow())
        )
        await audit_service.record_audit(
            db,
            action="refresh_reuse_detected",
            actor_id=row.user_id,
            resource_type="refresh_token",
            resource_id=row.jti,
            ip_address=ip,
        )
        # Persist the revocation immediately: the raised error below would
        # otherwise roll the whole transaction back (get_db rollback on error).
        await db.commit()
        raise UnauthorizedError("Refresh token reused — session revoked")

    now = utcnow()
    if ensure_utc(row.expires_at) <= now:
        raise UnauthorizedError("Refresh token expired")

    user = await db.scalar(
        select(User).where(User.id == row.user_id, User.deleted_at.is_(None))
    )
    if user is None or user.status != STATUS_ACTIVE:
        raise UnauthorizedError("Account unavailable")

    # Rotate: revoke old, issue new in the same family.
    row.revoked_at = now
    access_token, expires_in = create_access_token(
        user_id=str(user.id), role=user.role
    )
    new_token, meta = create_refresh_token(
        user_id=str(user.id), role=user.role, family_id=row.family_id
    )
    db.add(
        RefreshToken(
            user_id=user.id,
            jti=meta["jti"],
            family_id=meta["family_id"],
            expires_at=ensure_utc(meta["exp"]),
        )
    )
    await db.flush()
    return {
        "access_token": access_token,
        "refresh_token": new_token,
        "expires_in": expires_in,
        "user": user,
    }


async def logout(
    db: AsyncSession,
    *,
    refresh_token: str | None,
    user: User | None,
    ip: str | None = None,
) -> None:
    if refresh_token:
        try:
            claims = decode_token(refresh_token, expected_type="refresh")
            await db.execute(
                update(RefreshToken)
                .where(
                    RefreshToken.jti == claims["jti"],
                    RefreshToken.revoked_at.is_(None),
                )
                .values(revoked_at=utcnow())
            )
        except TokenError:
            pass  # idempotent logout
    await audit_service.record_audit(
        db,
        action="logout",
        actor_id=user.id if user else None,
        resource_type="user",
        resource_id=str(user.id) if user else None,
        ip_address=ip,
    )
    await db.flush()


async def revoke_all_sessions(db: AsyncSession, user_id: uuid.UUID) -> None:
    await db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=utcnow())
    )


# ---------------------------------------------------------------------------
# Password reset
# ---------------------------------------------------------------------------

async def create_password_reset(
    db: AsyncSession, data: ForgotPasswordRequest, *, ip: str | None = None
) -> None:
    """Always succeeds (no account enumeration); emails a one-time link."""
    limit_forgot(ip or "unknown")
    user = await db.scalar(
        select(User).where(User.email == data.email, User.deleted_at.is_(None))
    )
    if user is not None:
        token = new_opaque_secret()
        db.add(
            PasswordResetToken(
                user_id=user.id,
                token_hash=sha256_token(token),
                expires_at=utcnow() + timedelta(minutes=RESET_TTL_MINUTES),
            )
        )
        await audit_service.record_audit(
            db,
            action="password_reset_requested",
            actor_id=user.id,
            resource_type="user",
            resource_id=str(user.id),
            ip_address=ip,
        )
        await db.flush()
        await send_password_reset_email(user.email, reset_link_for(token))


async def reset_password(
    db: AsyncSession, data: ResetPasswordRequest, *, ip: str | None = None
) -> None:
    limit_reset(ip or "unknown")
    row = await db.scalar(
        select(PasswordResetToken).where(
            PasswordResetToken.token_hash == sha256_token(data.token)
        )
    )
    if (
        row is None
        or row.used_at is not None
        or ensure_utc(row.expires_at) <= utcnow()
    ):
        raise NotFoundError("Reset link is invalid or has expired")

    user = await db.scalar(
        select(User).where(User.id == row.user_id, User.deleted_at.is_(None))
    )
    if user is None:
        raise NotFoundError("Reset link is invalid or has expired")

    user.password_hash = hash_password(data.new_password)
    row.used_at = utcnow()
    await revoke_all_sessions(db, user.id)
    await audit_service.record_audit(
        db,
        action="password_reset_completed",
        actor_id=user.id,
        resource_type="user",
        resource_id=str(user.id),
        ip_address=ip,
    )
    await db.flush()


def request_ip(request: Any) -> str | None:
    try:
        return client_ip(request)
    except Exception:  # pragma: no cover
        return None
