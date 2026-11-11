"""In-memory sliding-window rate limiter for sensitive auth endpoints.

Per-process limits (sufficient for a single uvicorn worker; swap for a
Redis-backed limiter when running multiple workers in production).
"""

from __future__ import annotations

import time
from collections import defaultdict, deque
from threading import Lock
from typing import Hashable

from fastapi import Request

from app.core.exceptions import RateLimitError

_store: dict[Hashable, deque[float]] = defaultdict(deque)
_lock = Lock()


def _prune(bucket: deque[float], window_seconds: float, now: float) -> None:
    while bucket and now - bucket[0] > window_seconds:
        bucket.popleft()


def check_rate_limit(key: Hashable, *, limit: int, window_seconds: int) -> None:
    now = time.monotonic()
    with _lock:
        bucket = _store[key]
        _prune(bucket, window_seconds, now)
        if len(bucket) >= limit:
            raise RateLimitError(
                "Too many attempts. Please wait and try again shortly."
            )
        bucket.append(now)


def client_ip(request: Request) -> str:
    """Best-effort client identity for rate limiting (proxy-aware)."""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def reset_rate_limits() -> None:
    """Test helper."""
    with _lock:
        _store.clear()
