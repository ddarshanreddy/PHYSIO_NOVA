"""Notifications — /api/v1/notifications (contract section 11).

Any authenticated user; own notifications only.
"""

from __future__ import annotations

from fastapi import APIRouter, Query
from sqlalchemy import func, select

from app.core.dependencies import CurrentUser, DbSession, PaginationDep
from app.core.exceptions import ForbiddenError, NotFoundError
from app.database.base import utcnow
from app.models import Notification
from app.schemas.auth import CamelModel
from app.schemas.common import ok, resource
from app.schemas.domain import notification_payload

router = APIRouter(prefix="/notifications", tags=["notifications"])


class MarkReadIn(CamelModel):
    read: bool = True


@router.get("")
async def list_notifications(
    user: CurrentUser,
    db: DbSession,
    page: PaginationDep,
    unread: bool | None = Query(None, description="true = only unread"),
):
    stmt = select(Notification).where(Notification.user_id == user.id)
    count_stmt = (
        select(func.count())
        .select_from(Notification)
        .where(Notification.user_id == user.id)
    )
    if unread:
        stmt = stmt.where(Notification.is_read.is_(False))
        count_stmt = count_stmt.where(Notification.is_read.is_(False))

    total = int(await db.scalar(count_stmt) or 0)
    rows = (
        await db.scalars(
            stmt.order_by(Notification.created_at.desc())
            .offset(page.offset)
            .limit(page.limit)
        )
    ).all()
    return ok(page.envelope([notification_payload(n) for n in rows], total))


@router.patch("/{notification_id}/read")
async def mark_read(
    notification_id: str, body: MarkReadIn, user: CurrentUser, db: DbSession
):
    try:
        import uuid as _uuid

        nid = _uuid.UUID(notification_id)
    except (ValueError, TypeError):
        raise NotFoundError("Notification not found")

    note = await db.get(Notification, nid)
    if note is None:
        raise NotFoundError("Notification not found")
    if note.user_id != user.id:
        raise ForbiddenError("This notification belongs to another user")

    if body.read and not note.is_read:
        note.is_read = True
        note.read_at = utcnow()
    elif not body.read and note.is_read:
        note.is_read = False
        note.read_at = None
    await db.flush()
    return resource("notification", notification_payload(note))
