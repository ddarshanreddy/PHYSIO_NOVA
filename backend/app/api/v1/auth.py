"""Authentication endpoints — /api/v1/auth/* (contract section 3)."""

from __future__ import annotations

from fastapi import APIRouter, Request, Response, status

from app.core.config import settings
from app.core.dependencies import CurrentUser, DbSession, OptionalUser
from app.core.rate_limit import client_ip
from app.core.security import clear_auth_cookies, set_auth_cookies
from app.schemas.auth import (
    ForgotPasswordRequest,
    LoginRequest,
    RegisterDoctorRequest,
    RegisterPatientRequest,
    ResetPasswordRequest,
)
from app.schemas.common import ok, resource
from app.schemas.user import user_payload
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


def _ua(request: Request) -> str | None:
    return request.headers.get("user-agent")


@router.post("/register/patient", status_code=status.HTTP_201_CREATED)
async def register_patient(
    data: RegisterPatientRequest,
    request: Request,
    response: Response,
    db: DbSession,
):
    ip = client_ip(request)
    auth_service.limit_register(ip)
    user = await auth_service.register_patient(
        db, data, ip=ip, user_agent=_ua(request)
    )
    # Patient registration auto-issues the session (contract).
    session = await auth_service.issue_session(
        db, user, ip=ip, user_agent=_ua(request)
    )
    set_auth_cookies(response, session["access_token"], session["refresh_token"])
    return resource("user", user_payload(user), message="Account created")


@router.post("/register/doctor", status_code=status.HTTP_201_CREATED)
async def register_doctor(data: RegisterDoctorRequest, request: Request, db: DbSession):
    ip = client_ip(request)
    auth_service.limit_register(ip)
    user = await auth_service.register_doctor(db, data, ip=ip, user_agent=_ua(request))
    # No session until an admin approves the license (isVerified=false).
    return resource(
        "user",
        None,
        message="Doctor registration received. Account pending verification.",
    )


@router.post("/login")
async def login(data: LoginRequest, request: Request, response: Response, db: DbSession):
    ip = client_ip(request)
    user = await auth_service.authenticate(db, data, ip=ip)
    session = await auth_service.issue_session(
        db, user, ip=ip, user_agent=_ua(request)
    )
    set_auth_cookies(response, session["access_token"], session["refresh_token"])
    # Frontend reads data.user and data.expiresIn.
    return ok({"user": user_payload(user), "expiresIn": session["expires_in"]})


@router.post("/logout")
async def logout(
    request: Request, response: Response, db: DbSession, user: OptionalUser
):
    """Idempotent: always clears cookies, even with a stale/absent token."""
    refresh_token = request.cookies.get(settings.REFRESH_COOKIE_NAME)
    await auth_service.logout(
        db,
        refresh_token=refresh_token,
        user=user,
        ip=client_ip(request),
    )
    clear_auth_cookies(response)
    return ok(None, message="Signed out")


@router.get("/me")
async def me(user: CurrentUser):
    return resource("user", user_payload(user))


@router.post("/refresh")
async def refresh(request: Request, response: Response, db: DbSession):
    refresh_token = request.cookies.get(settings.REFRESH_COOKIE_NAME)
    if not refresh_token:
        auth_header = request.headers.get("authorization") or ""
        if auth_header.lower().startswith("bearer "):
            refresh_token = auth_header[7:].strip()
    if not refresh_token:
        from app.core.exceptions import UnauthorizedError

        raise UnauthorizedError("Refresh token missing")

    session = await auth_service.refresh_session(
        db, refresh_token, ip=client_ip(request)
    )
    set_auth_cookies(response, session["access_token"], session["refresh_token"])
    return ok(
        {
            "user": user_payload(session["user"]),
            "expiresIn": session["expires_in"],
        }
    )


@router.post("/forgot-password")
async def forgot_password(data: ForgotPasswordRequest, request: Request, db: DbSession):
    await auth_service.create_password_reset(db, data, ip=client_ip(request))
    # Generic response always — no account enumeration.
    return ok(
        None,
        message=(
            "If an account exists for this email, password reset instructions "
            "have been sent."
        ),
    )


@router.post("/reset-password")
async def reset_password(data: ResetPasswordRequest, request: Request, db: DbSession):
    await auth_service.reset_password(db, data, ip=client_ip(request))
    return ok(None, message="Password updated. Please sign in again.")
