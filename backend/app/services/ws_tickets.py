"""One-time, short-lived WebSocket auth tickets.

Contract (section 13): "Authenticate with a short-lived ticket (query param or
first-message auth) — never long-lived JWTs in URLs." Tickets are issued via
POST /sessions/{id}/ws-ticket and consumed on first WS connect. Storage is
in-memory (same tradeoff as the rate limiter; documented).
"""

from __future__ import annotations

import secrets
import time
import uuid

TICKET_TTL_SECONDS = 60
MAX_TICKETS = 10_000

_tickets: dict[str, tuple[uuid.UUID, float]] = {}


def _prune() -> None:
    now = time.monotonic()
    expired = [k for k, (_, exp) in _tickets.items() if exp <= now]
    for k in expired:
        _tickets.pop(k, None)
    if len(_tickets) > MAX_TICKETS:  # hard cap against memory abuse
        for k in list(_tickets)[: len(_tickets) - MAX_TICKETS]:
            _tickets.pop(k, None)


def issue_ticket(user_id: uuid.UUID) -> str:
    _prune()
    token = secrets.token_urlsafe(32)
    _tickets[token] = (user_id, time.monotonic() + TICKET_TTL_SECONDS)
    return token


def consume_ticket(token: str) -> uuid.UUID | None:
    """One-time consumption — returns the user or None (unknown/expired)."""
    _prune()
    entry = _tickets.pop(token, None)
    if entry is None:
        return None
    user_id, expires_at = entry
    if time.monotonic() > expires_at:
        return None
    return user_id


def clear_tickets() -> None:
    _tickets.clear()
