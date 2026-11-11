"""Reusable FastAPI dependencies: current user resolution + pagination."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated, Any, Sequence

from fastapi import Depends, Query, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import TokenError, decode_token
from app.database.connection import get_db
from app.models import User

DbSession = Annotated[AsyncSession, Depends(get_db)]


def _extract_token(request: Request, cookie_name: str, expected_type: str) -> str | None:
    token = request.cookies.get(cookie_name)
    if token:
        return token
    auth_header = request.headers.get("authorization") or ""
    if auth_header.lower().startswith("bearer "):
        return auth_header[7:].strip()
    # WebSocket clients may pass the access token as a query parameter.
    if expected_type == "access":
        qp = request.query_params.get("token")
        if qp:
            return qp
    return None


async def _resolve_user(request: Request, db: AsyncSession) -> User | None:
    from app.core.config import settings

    raw = _extract_token(request, settings.ACCESS_COOKIE_NAME, "access")
    if not raw:
        return None
    try:
        claims = decode_token(raw, expected_type="access")
    except TokenError:
        return None
    user = await db.scalar(
        select(User).where(User.id == claims["sub"], User.deleted_at.is_(None))
    )
    if user is None:
        return None
    # Role is re-read from the database on every request: a demoted or
    # suspended account can never ride an old token's claims.
    if user.status != "active":
        raise ForbiddenError("Account is not active", code="account_inactive")
    return user


async def get_optional_user(request: Request, db: DbSession) -> User | None:
    return await _resolve_user(request, db)


async def get_current_user(request: Request, db: DbSession) -> User:
    user = await _resolve_user(request, db)
    if user is None:
        raise UnauthorizedError("Not authenticated")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
OptionalUser = Annotated[User | None, Depends(get_optional_user)]


@dataclass(frozen=True)
class Pagination:
    page: int
    page_size: int

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size

    @property
    def limit(self) -> int:
        return self.page_size

    def envelope(self, items: Sequence[Any], total: int) -> dict[str, Any]:
        """Envelope for paginated payloads, per the frontend API contract."""
        total_pages = max(1, -(-total // self.page_size)) if self.page_size else 1
        return {
            "items": list(items),
            "page": self.page,
            "page_size": self.page_size,
            "total": total,
            "total_pages": total_pages,
        }


def get_pagination(
    page: int = Query(1, ge=1, description="1-based page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
) -> Pagination:
    return Pagination(page=page, page_size=page_size)


PaginationDep = Annotated[Pagination, Depends(get_pagination)]
