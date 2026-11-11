"""Password hashing, JWT issuance/verification and secure cookie helpers.

No secret ever ships to the browser: access + refresh JWTs are delivered as
httpOnly cookies (with a Bearer fallback for non-browser API clients).
"""

from __future__ import annotations

import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Literal

import jwt
from fastapi import Response
from pwdlib import PasswordHash

from app.core.config import settings

try:
    # Argon2id (OWASP-preferred). PasswordHash.recommended() returns an
    # Argon2Hasher; argon2-cffi is pulled in by the pwdlib[argon2] extra.
    _password_hash = PasswordHash.recommended()
except ImportError as exc:  # pragma: no cover — dependency wiring failure
    raise RuntimeError(
        "Password hashing backend unavailable. Install backend requirements "
        "with the argon2 extra: pip install -r requirements.txt"
    ) from exc

# Pre-computed hash used to equalize timing for unknown accounts.
_dummy_hash = _password_hash.hash("timing-equalization-placeholder")


class TokenError(Exception):
    """Raised when a JWT is missing, malformed, expired or wrongly scoped."""


def hash_password(plain: str) -> str:
    return _password_hash.hash(plain)


def verify_password(plain: str, hashed: str | None) -> bool:
    if not hashed:
        # Equalize timing for unknown accounts.
        _password_hash.verify(plain, _dummy_hash)
        return False
    try:
        return _password_hash.verify(plain, hashed)
    except Exception:
        return False


def dummy_verify_password() -> None:
    """Constant-time work for unknown accounts during login."""
    _password_hash.verify("anything", _dummy_hash)


def sha256_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def create_access_token(*, user_id: str, role: str) -> tuple[str, int]:
    """Short-lived access JWT. Returns (token, expires_in_seconds)."""
    now = _utcnow()
    expires_in = settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    payload = {
        "sub": user_id,
        "role": role,
        "type": "access",
        "iat": now,
        "exp": now + timedelta(seconds=expires_in),
        "jti": uuid.uuid4().hex,
    }
    token = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return token, expires_in


def create_refresh_token(
    *, user_id: str, role: str, jti: str | None = None, family_id: str | None = None
) -> tuple[str, dict[str, Any]]:
    """Refresh JWT bound to a server-side session row (rotation/reuse detection)."""
    now = _utcnow()
    jti = jti or uuid.uuid4().hex
    family_id = family_id or uuid.uuid4().hex
    payload = {
        "sub": user_id,
        "role": role,
        "type": "refresh",
        "iat": now,
        "exp": now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        "jti": jti,
        "family": family_id,
    }
    token = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return token, {"jti": jti, "family_id": family_id, "exp": payload["exp"]}


def decode_token(
    token: str, *, expected_type: Literal["access", "refresh"] = "access"
) -> dict[str, Any]:
    """Validate signature, expiry and claims. Raises TokenError on failure."""
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
            options={"require": ["exp", "iat", "sub", "type"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise TokenError("Token has expired") from exc
    except jwt.PyJWTError as exc:
        raise TokenError("Invalid token") from exc

    if payload.get("type") != expected_type:
        raise TokenError("Invalid token scope")
    if not payload.get("sub") or not payload.get("role"):
        raise TokenError("Malformed token claims")
    return payload


# ---------------------------------------------------------------------------
# Cookie helpers — httpOnly so JavaScript can never read session material.
# ---------------------------------------------------------------------------

def set_auth_cookies(response: Response, access_token: str, refresh_token: str) -> None:
    common = {
        "httponly": True,
        "samesite": settings.COOKIE_SAMESITE,
        "secure": settings.secure_cookies,
    }
    response.set_cookie(
        settings.ACCESS_COOKIE_NAME,
        access_token,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
        **common,
    )
    response.set_cookie(
        settings.REFRESH_COOKIE_NAME,
        refresh_token,
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 3600,
        path=settings.REFRESH_COOKIE_PATH,
        **common,
    )


def clear_auth_cookies(response: Response) -> None:
    response.delete_cookie(settings.ACCESS_COOKIE_NAME, path="/")
    response.delete_cookie(
        settings.REFRESH_COOKIE_NAME, path=settings.REFRESH_COOKIE_PATH
    )


def new_opaque_secret() -> str:
    return secrets.token_urlsafe(32)
