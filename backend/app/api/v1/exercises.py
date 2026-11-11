"""Exercise library — /api/v1/exercises (contract section 6)."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from pydantic import Field
from sqlalchemy import func, or_, select

from app.core.dependencies import CurrentUser, DbSession, PaginationDep
from app.core.exceptions import ForbiddenError, NotFoundError
from app.database.base import utcnow
from app.models import Exercise, ExerciseVideo, User
from app.schemas.auth import CamelModel
from app.schemas.common import ok, resource
from app.schemas.domain import exercise_payload
from app.services import storage

router = APIRouter(prefix="/exercises", tags=["exercises"])


class ExerciseIn(CamelModel):
    title: str = Field(min_length=2, max_length=255)
    condition_id: str | None = None
    body_region: str
    description: str = ""
    video_url: str | None = None
    thumbnail_url: str | None = None
    target_muscles: list[str] = []
    target_reps: int = Field(default=10, ge=1, le=200)
    target_sets: int = Field(default=3, ge=1, le=20)
    target_duration_seconds: int = Field(default=180, ge=5, le=7200)
    difficulty: str = "Beginner"
    posture_guidelines: list[str] = []
    common_mistakes: list[str] = []
    correction_prompts: list[str] = []


def _uuid(value: str, what: str) -> uuid.UUID:
    try:
        return uuid.UUID(value)
    except (ValueError, TypeError):
        raise NotFoundError(f"Invalid {what} id")


def _require_writer(user: User) -> None:
    if user.role == "admin":
        return
    if user.role == "doctor" and user.is_verified:
        return
    raise ForbiddenError("Verified doctor or administrator role required")


def _require_editor(user: User, ex: Exercise) -> None:
    if user.role == "admin":
        return
    if user.role == "doctor" and user.is_verified and (
        ex.created_by_id is None or ex.created_by_id == user.id
    ):
        return
    raise ForbiddenError("Not permitted to modify this exercise")


@router.get("")
async def list_exercises(
    user: CurrentUser,
    db: DbSession,
    page: PaginationDep,
    condition_id: str | None = None,
    body_region: str | None = None,
    difficulty: str | None = None,
    q: str | None = None,
):
    """Paginated library with optional filters."""
    stmt = select(Exercise).where(Exercise.deleted_at.is_(None))
    count_stmt = (
        select(func.count()).select_from(Exercise).where(Exercise.deleted_at.is_(None))
    )
    if condition_id:
        cid = _uuid(condition_id, "condition")
        stmt = stmt.where(Exercise.condition_id == cid)
        count_stmt = count_stmt.where(Exercise.condition_id == cid)
    if body_region:
        stmt = stmt.where(Exercise.body_region == body_region)
        count_stmt = count_stmt.where(Exercise.body_region == body_region)
    if difficulty:
        stmt = stmt.where(Exercise.difficulty == difficulty)
        count_stmt = count_stmt.where(Exercise.difficulty == difficulty)
    if q:
        like = f"%{q.strip().lower()}%"
        cond = or_(
            func.lower(Exercise.title).like(like),
            func.lower(Exercise.description).like(like),
        )
        stmt = stmt.where(cond)
        count_stmt = count_stmt.where(cond)

    total = int(await db.scalar(count_stmt) or 0)
    rows = (
        await db.scalars(
            stmt.order_by(Exercise.title).offset(page.offset).limit(page.limit)
        )
    ).all()
    return ok(page.envelope([exercise_payload(e) for e in rows], total))


@router.get("/{exercise_id}")
async def get_exercise(exercise_id: str, user: CurrentUser, db: DbSession):
    eid = _uuid(exercise_id, "exercise")
    ex = await db.scalar(
        select(Exercise).where(Exercise.id == eid, Exercise.deleted_at.is_(None))
    )
    if ex is None:
        raise NotFoundError("Exercise not found")
    return resource("exercise", exercise_payload(ex))


@router.post("", status_code=201)
async def create_exercise(data: ExerciseIn, user: CurrentUser, db: DbSession):
    _require_writer(user)
    cond_id = None
    if data.condition_id:
        cond_id = _uuid(data.condition_id, "condition")
        from app.models import Condition

        cond = await db.scalar(
            select(Condition).where(Condition.id == cond_id, Condition.deleted_at.is_(None))
        )
        if cond is None:
            raise NotFoundError("Condition not found")
    ex = Exercise(
        title=data.title.strip(),
        condition_id=cond_id,
        body_region=data.body_region,
        description=data.description,
        video_url=data.video_url,
        thumbnail_url=data.thumbnail_url,
        target_muscles=data.target_muscles,
        target_reps=data.target_reps,
        target_sets=data.target_sets,
        target_duration_seconds=data.target_duration_seconds,
        difficulty=data.difficulty,
        posture_guidelines=data.posture_guidelines,
        common_mistakes=data.common_mistakes,
        correction_prompts=data.correction_prompts,
        created_by_id=user.id,
    )
    db.add(ex)
    await db.flush()
    await db.refresh(ex)  # populate selectin relations (condition, videos)
    return resource("exercise", exercise_payload(ex))


@router.put("/{exercise_id}")
async def update_exercise(
    exercise_id: str, data: ExerciseIn, user: CurrentUser, db: DbSession
):
    eid = _uuid(exercise_id, "exercise")
    ex = await db.scalar(
        select(Exercise).where(Exercise.id == eid, Exercise.deleted_at.is_(None))
    )
    if ex is None:
        raise NotFoundError("Exercise not found")
    _require_editor(user, ex)

    ex.title = data.title.strip()
    if data.condition_id:
        ex.condition_id = _uuid(data.condition_id, "condition")
    ex.body_region = data.body_region
    ex.description = data.description
    ex.video_url = data.video_url
    ex.thumbnail_url = data.thumbnail_url
    ex.target_muscles = data.target_muscles
    ex.target_reps = data.target_reps
    ex.target_sets = data.target_sets
    ex.target_duration_seconds = data.target_duration_seconds
    ex.difficulty = data.difficulty
    ex.posture_guidelines = data.posture_guidelines
    ex.common_mistakes = data.common_mistakes
    ex.correction_prompts = data.correction_prompts
    await db.flush()
    return resource("exercise", exercise_payload(ex))


@router.delete("/{exercise_id}")
async def delete_exercise(exercise_id: str, user: CurrentUser, db: DbSession):
    """Soft-delete: admin, or the doctor who created it."""
    eid = _uuid(exercise_id, "exercise")
    ex = await db.scalar(
        select(Exercise).where(Exercise.id == eid, Exercise.deleted_at.is_(None))
    )
    if ex is None:
        raise NotFoundError("Exercise not found")
    if user.role != "admin" and ex.created_by_id != user.id:
        raise ForbiddenError("Not permitted to delete this exercise")
    ex.deleted_at = utcnow()
    await db.flush()
    return ok(None, message="Exercise removed")


@router.post("/{exercise_id}/videos", status_code=201)
async def upload_exercise_video(
    exercise_id: str,
    user: CurrentUser,
    db: DbSession,
    request: Request,
    file: UploadFile = File(...),
    isPrimary: bool = Form(False),
):
    """Attach a demonstration video (multipart) — server re-validates type/size."""
    _require_writer(user)
    eid = _uuid(exercise_id, "exercise")
    ex = await db.scalar(
        select(Exercise).where(Exercise.id == eid, Exercise.deleted_at.is_(None))
    )
    if ex is None:
        raise NotFoundError("Exercise not found")

    data, client_mime = await storage.read_upload(file, kind="video")
    mime = storage.validate_video(file.filename or "video.mp4", data, client_mime)
    stored = storage.save_local("exercise_videos", file.filename or "video.mp4", data, mime)
    absolute_url = str(request.base_url).rstrip("/") + "/" + storage.signed_url_for(stored.key)

    if isPrimary:
        for other in (
            await db.scalars(
                select(ExerciseVideo).where(
                    ExerciseVideo.exercise_id == eid, ExerciseVideo.is_primary.is_(True)
                )
            )
        ).all():
            other.is_primary = False

    video = ExerciseVideo(
        exercise_id=eid,
        storage_key=stored.key,
        download_url=absolute_url,
        mime_type=mime,
        size_bytes=stored.size_bytes,
        is_primary=isPrimary,
        uploaded_by_id=user.id,
    )
    db.add(video)
    if isPrimary or not ex.video_url:
        ex.video_url = absolute_url
    await db.flush()
    return resource("exercise", exercise_payload(ex), message="Video uploaded")
