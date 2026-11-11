"""Live rehab telemetry — WS /ws/rehab/{session_id} (contract section 13).

Auth: one-time ticket (`?token=` from POST /sessions/{id}/ws-ticket), an access
JWT in `?token=`, or first-message auth `{"type":"auth","token":...}` — never a
long-lived token in the URL. Server → client: session_state, rep_count,
angle_update, posture_feedback, ping. Client → server: heartbeat,
client_frame_meta, pose_update (frames stay client-side).
"""

from __future__ import annotations

import asyncio
import json
import time
import uuid
from typing import Any

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy import select

from app.core.config import settings
from app.core.security import TokenError, decode_token
from app.database.connection import session_scope
from app.models import DoctorPatientAssignment, ExerciseSession, PostureDetectionEvent, User
from app.services.realtime import Conn, manager
from app.services.ws_tickets import consume_ticket

router = APIRouter()

AUTH_TIMEOUT_SECONDS = 10
MAX_ALERTS_PER_SECOND = 2


async def _resolve_user(ws: WebSocket) -> uuid.UUID | None:
    """Query ticket/JWT first; fall back to first-message auth."""
    token = ws.query_params.get("token")
    if token:
        uid = consume_ticket(token)
        if uid is not None:
            return uid
        try:
            claims = decode_token(token, expected_type="access")
            return uuid.UUID(claims["sub"])
        except (TokenError, ValueError):
            return None

    try:
        raw = await asyncio.wait_for(ws.receive(), timeout=AUTH_TIMEOUT_SECONDS)
    except asyncio.TimeoutError:
        return None
    if raw.get("type") == "websocket.disconnect":
        return None
    try:
        msg = json.loads(raw.get("text") or "")
    except (json.JSONDecodeError, TypeError):
        return None
    if not isinstance(msg, dict) or msg.get("type") != "auth":
        return None
    token = msg.get("token")
    if not isinstance(token, str) or not token:
        return None
    uid = consume_ticket(token)
    if uid is not None:
        return uid
    try:
        claims = decode_token(token, expected_type="access")
        return uuid.UUID(claims["sub"])
    except (TokenError, ValueError):
        return None


async def _authorize(db, session_id: uuid.UUID, user: User) -> ExerciseSession | None:
    """Return the session when allowed, else None (caller maps to 4404/4403)."""
    session = await db.scalar(
        select(ExerciseSession).where(ExerciseSession.id == session_id)
    )
    if session is None:
        return None  # 4404
    if user.role == "admin" or session.patient_id == user.id:
        return session
    if user.role == "doctor":
        row = await db.scalar(
            select(DoctorPatientAssignment.id).where(
                DoctorPatientAssignment.doctor_id == user.id,
                DoctorPatientAssignment.patient_id == session.patient_id,
                DoctorPatientAssignment.is_active.is_(True),
            )
        )
        if row is not None:
            return session
    return None  # treated as 4403 (exists but not ours)


async def _close(ws: WebSocket, code: int, reason: str) -> None:
    try:
        await ws.close(code=code, reason=reason)
    except Exception:
        pass


def _aware(dt) -> str | None:
    if dt is None:
        return None
    return dt.isoformat()


@router.websocket("/ws/rehab/{session_id}")
async def rehab_socket(ws: WebSocket, session_id: str):
    await ws.accept()

    try:
        sid = uuid.UUID(session_id)
    except (ValueError, TypeError):
        await _close(ws, 4404, "Session not found")
        return

    user_id = await _resolve_user(ws)
    if user_id is None:
        await _close(ws, 4401, "Authentication failed")
        return

    async with session_scope() as db:
        user = await db.get(User, user_id)
        if user is None or user.status != "active":
            await _close(ws, 4401, "Account unavailable")
            return
        session = await _authorize(db, sid, user)
        if session is None:
            exists = (
                await db.scalar(
                    select(ExerciseSession.id).where(ExerciseSession.id == sid)
                )
            ) is not None
            await _close(
                ws, 4403 if exists else 4404,
                "Not authorized" if exists else "Session not found",
            )
            return
        state: dict[str, Any] = {
            "sessionId": str(session.id),
            "status": session.status,
            "repsTarget": session.reps_target,
            "repsCompleted": session.reps_completed,
            "accuracyScore": session.accuracy_score,
            "exerciseId": str(session.exercise_id),
            "exerciseTitle": session.exercise.title if session.exercise else None,
            "startedAt": _aware(session.started_at),
        }

    conn = await manager.connect(str(sid), ws, user_id)
    await manager.send(
        conn, {"type": "session_state", "data": state, "ts": time.time()}
    )

    last_alert = 0.0
    try:
        while True:
            try:
                raw = await asyncio.wait_for(
                    ws.receive(), timeout=settings.WS_HEARTBEAT_SECONDS
                )
            except asyncio.TimeoutError:
                if not await manager.send(conn, {"type": "ping", "ts": time.time()}):
                    break
                continue

            if raw.get("type") == "websocket.disconnect":
                break
            try:
                msg = json.loads(raw.get("text") or "")
            except (json.JSONDecodeError, TypeError):
                await manager.send(
                    conn, {"type": "error", "data": {"message": "Invalid JSON"}}
                )
                continue
            if not isinstance(msg, dict):
                continue

            kind = msg.get("type")
            data = msg.get("data") if isinstance(msg.get("data"), dict) else {}

            if kind == "heartbeat":
                await manager.send(conn, {"type": "pong", "ts": time.time()})
                continue

            if kind == "client_frame_meta":
                # Frames stay client-side; server only acknowledges metadata.
                await manager.send(conn, {"type": "ack", "data": {"for": "client_frame_meta"}})
                continue

            if kind == "pose_update":
                reps = data.get("repCount")
                if isinstance(reps, int) and 0 <= reps <= 10000 and reps != state["repsCompleted"]:
                    state["repsCompleted"] = reps
                    await manager.broadcast(
                        str(sid),
                        {
                            "type": "rep_count",
                            "data": {"repsCompleted": reps, "repsTarget": state["repsTarget"]},
                            "ts": time.time(),
                        },
                    )

                angles = data.get("jointAngles")
                if isinstance(angles, list) and angles:
                    await manager.broadcast(
                        str(sid),
                        {"type": "angle_update", "data": {"jointAngles": angles[:64]}, "ts": time.time()},
                    )

                alert = data.get("postureAlert")
                if isinstance(alert, dict) and alert:
                    now = time.monotonic()
                    if now - last_alert >= 1.0 / MAX_ALERTS_PER_SECOND:
                        last_alert = now
                        try:
                            async with session_scope() as db:
                                db.add(
                                    PostureDetectionEvent(
                                        session_id=sid,
                                        exercise_id=uuid.UUID(state["exerciseId"]),
                                        event_type=str(alert.get("type", "alert"))[:40],
                                        severity=str(alert.get("severity", "medium"))[:20]
                                        if alert.get("severity")
                                        else "medium",
                                        joint=str(alert.get("joint", ""))[:60] or None,
                                        rep_index=int(state["repsCompleted"]),
                                        details={
                                            k: alert[k]
                                            for k in ("message", "angle", "targetAngle")
                                            if k in alert
                                        },
                                    )
                                )
                        except Exception:
                            pass  # telemetry persistence must not kill the socket
                    await manager.broadcast(
                        str(sid),
                        {"type": "posture_feedback", "data": alert, "ts": time.time()},
                    )
                continue

            await manager.send(
                conn,
                {"type": "error", "data": {"message": f"Unknown event type: {kind!r}"}},
            )
    except WebSocketDisconnect:
        pass
    finally:
        await manager.disconnect(str(sid), ws)
