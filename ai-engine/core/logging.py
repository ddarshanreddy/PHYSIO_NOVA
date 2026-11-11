"""Structured, single-line logging for the inference service.

Kept deliberately dependency-free (stdlib `logging`) so the engine has no
logging framework coupling with the backend.
"""

from __future__ import annotations

import logging
import sys

from core.config import settings

_CONFIGURED = False
_FORMAT = "%(asctime)s %(levelname)-7s %(name)s: %(message)s"


def configure(level: str | None = None) -> None:
    """Idempotently configure root logging (safe to call from tests)."""
    global _CONFIGURED
    if _CONFIGURED:
        return
    logging.basicConfig(
        level=(level or settings.LOG_LEVEL).upper(),
        format=_FORMAT,
        stream=sys.stderr,
        force=True,
    )
    # Third-party CV/ML libraries are extremely chatty at DEBUG.
    for noisy in ("matplotlib", "PIL", "uvicorn.access"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
    _CONFIGURED = True


def get_logger(name: str) -> logging.Logger:
    configure()
    return logging.getLogger(name)
