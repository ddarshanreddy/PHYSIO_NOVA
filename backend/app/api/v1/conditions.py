"""Condition catalog — /api/v1/conditions (contract addition, documented).

Read: any authenticated. Write: verified doctor (creator) or admin.
Conditions are NEVER auto-prescribed — a doctor must create a Prescription.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import func, or_, select

from app.core.dependencies import CurrentUser, DbSession, PaginationDep
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.database.base import utcnow
from app.models import Condition, User
from app.schemas.auth import CamelModel
from app.schemas.common import ok, resource
from app.schemas.domain import condition_payload

router = APIRouter(prefix="/conditions", tags=["conditions"])


class ConditionIn(CamelModel):
    name: str
    sub_category: str | None = None
    description: str = ""
    body_region: str
    exercise_instructions: list[str] = []
    safety_precautions: list[str] = []
    contraindications: list[str] = []
    rehab_goals: list[str] = []
    recommended_exercise_id: str | None = None


def _uuid(value: str, what: str) -> uuid.UUID:
    try:
        return uuid.UUID(value)
    except (ValueError, TypeError):
        raise NotFoundError(f"Invalid {what} id")


def _require_writer(user: User) -> None:
    """Catalog writes: admin or any license-verified doctor (documented)."""
    if user.role == "admin":
        return
    if user.role == "doctor" and user.is_verified:
        return
    raise ForbiddenError("Verified doctor or administrator role required")


@router.get("")
async def list_conditions(
    user: CurrentUser,
    db: DbSession,
    page: PaginationDep,
    q: str | None = None,
    body_region: str | None = None,
):
    """Paginated condition catalog (PhysiotherapyCondition[])."""
    stmt = select(Condition).where(Condition.deleted_at.is_(None))
    count_stmt = (
        select(func.count()).select_from(Condition).where(Condition.deleted_at.is_(None))
    )
    if q:
        like = f"%{q.strip().lower()}%"
        cond = or_(
            func.lower(Condition.name).like(like),
            func.lower(Condition.description).like(like),
            func.lower(Condition.sub_category).like(like),
        )
        stmt = stmt.where(cond)
        count_stmt = count_stmt.where(cond)
    if body_region:
        stmt = stmt.where(Condition.body_region == body_region)
        count_stmt = count_stmt.where(Condition.body_region == body_region)

    total = int(await db.scalar(count_stmt) or 0)
    rows = (
        await db.scalars(
            stmt.order_by(Condition.name).offset(page.offset).limit(page.limit)
        )
    ).all()
    return ok(page.envelope([condition_payload(c) for c in rows], total))


@router.get("/{condition_id}")
async def get_condition(condition_id: str, user: CurrentUser, db: DbSession):
    cid = _uuid(condition_id, "condition")
    cond = await db.scalar(
        select(Condition).where(Condition.id == cid, Condition.deleted_at.is_(None))
    )
    if cond is None:
        raise NotFoundError("Condition not found")
    return resource("condition", condition_payload(cond))


@router.post("", status_code=201)
async def create_condition(
    data: ConditionIn, user: CurrentUser, db: DbSession
):
    _require_writer(user)
    exists = await db.scalar(
        select(Condition.id).where(
            func.lower(Condition.name) == data.name.strip().lower(),
            Condition.deleted_at.is_(None),
        )
    )
    if exists:
        raise ConflictError("A condition with this name already exists")

    rec_id = None
    if data.recommended_exercise_id:
        rec_id = _uuid(data.recommended_exercise_id, "exercise")
    cond = Condition(
        name=data.name.strip(),
        sub_category=data.sub_category,
        description=data.description,
        body_region=data.body_region,
        exercise_instructions=data.exercise_instructions,
        safety_precautions=data.safety_precautions,
        contraindications=data.contraindications,
        rehab_goals=data.rehab_goals,
        recommended_exercise_id=rec_id,
    )
    db.add(cond)
    await db.flush()
    await db.refresh(cond)  # populate recommended_exercise relation
    return resource("condition", condition_payload(cond))


@router.put("/{condition_id}")
async def update_condition(
    condition_id: str, data: ConditionIn, user: CurrentUser, db: DbSession
):
    cid = _uuid(condition_id, "condition")
    cond = await db.scalar(
        select(Condition).where(Condition.id == cid, Condition.deleted_at.is_(None))
    )
    if cond is None:
        raise NotFoundError("Condition not found")
    _require_writer(user)

    cond.name = data.name.strip()
    cond.sub_category = data.sub_category
    cond.description = data.description
    cond.body_region = data.body_region
    cond.exercise_instructions = data.exercise_instructions
    cond.safety_precautions = data.safety_precautions
    cond.contraindications = data.contraindications
    cond.rehab_goals = data.rehab_goals
    if data.recommended_exercise_id:
        cond.recommended_exercise_id = _uuid(data.recommended_exercise_id, "exercise")
    await db.flush()
    return resource("condition", condition_payload(cond))


@router.delete("/{condition_id}")
async def delete_condition(condition_id: str, user: CurrentUser, db: DbSession):
    """Soft-delete (admin only) — prescriptions referencing it keep working."""
    if user.role != "admin":
        raise ForbiddenError("Administrator role required")
    cid = _uuid(condition_id, "condition")
    cond = await db.scalar(
        select(Condition).where(Condition.id == cid, Condition.deleted_at.is_(None))
    )
    if cond is None:
        raise NotFoundError("Condition not found")
    cond.deleted_at = utcnow()
    await db.flush()
    return ok(None, message="Condition removed")
