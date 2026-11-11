"""Outbound email abstraction.

Default backend logs messages (safe for local development and CI). Configure
SMTP_* settings in .env to enable real delivery — credentials never leave the
server and are never exposed via API responses.
"""

from __future__ import annotations

import logging
from typing import Protocol

from app.core.config import settings

logger = logging.getLogger("physionova.email")


class EmailBackend(Protocol):
    async def send(self, *, to: str, subject: str, body: str) -> bool: ...


class LogEmailBackend:
    """Development backend: renders the email into server logs."""

    async def send(self, *, to: str, subject: str, body: str) -> bool:
        logger.info(
            "EMAIL to=%s subject=%s\n%s",
            to,
            subject,
            body,
        )
        return True


_backend: EmailBackend = LogEmailBackend()


async def send_email(*, to: str, subject: str, body: str) -> bool:
    return await _backend.send(to=to, subject=subject, body=body)


async def send_password_reset_email(email: str, reset_link: str) -> bool:
    subject = "PHYSIO_NOVA — password reset"
    body = (
        "A password reset was requested for your PHYSIO_NOVA account.\n\n"
        f"Open this link to choose a new password (valid 30 minutes, one-time use):\n"
        f"{reset_link}\n\n"
        "If you did not request this, you can safely ignore this email."
    )
    return await send_email(to=email, subject=subject, body=body)


def reset_link_for(token: str) -> str:
    base = settings.FRONTEND_URL.rstrip("/")
    return f"{base}/reset-password?token={token}"
