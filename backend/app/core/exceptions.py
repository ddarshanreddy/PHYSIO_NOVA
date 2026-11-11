"""Application error types mapped to FastAPI's {"detail": ...} error shape."""

from __future__ import annotations

from typing import Any


class AppError(Exception):
    """Business/authorization error carrying an HTTP status and safe detail."""

    def __init__(self, detail: str, status_code: int = 400, code: str | None = None):
        super().__init__(detail)
        self.detail = detail
        self.status_code = status_code
        self.code = code

    def to_payload(self) -> dict[str, Any]:
        payload: dict[str, Any] = {"detail": self.detail}
        if self.code:
            payload["code"] = self.code
        return payload


class NotFoundError(AppError):
    def __init__(self, detail: str = "Resource not found"):
        super().__init__(detail, status_code=404, code="not_found")


class ForbiddenError(AppError):
    def __init__(self, detail: str = "Not permitted", code: str = "forbidden"):
        super().__init__(detail, status_code=403, code=code)


class UnauthorizedError(AppError):
    def __init__(self, detail: str = "Not authenticated", code: str = "unauthenticated"):
        super().__init__(detail, status_code=401, code=code)


class ConflictError(AppError):
    def __init__(self, detail: str = "Resource already exists"):
        super().__init__(detail, status_code=409, code="conflict")


class RateLimitError(AppError):
    def __init__(self, detail: str = "Too many requests, please retry later"):
        super().__init__(detail, status_code=429, code="rate_limited")


class ValidationAppError(AppError):
    def __init__(self, detail: str = "Invalid input"):
        super().__init__(detail, status_code=422, code="validation_error")
