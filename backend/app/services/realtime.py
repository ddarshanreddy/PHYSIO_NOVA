"""WebSocket connection registry for live rehab sessions (contract section 13).

Rooms are keyed by session id. Every send is serialized per-connection so HTTP
endpoints (e.g. session completion) can safely broadcast while a socket's own
receive loop is also writing.
"""

from __future__ import annotations

import asyncio
import uuid
from dataclasses import dataclass, field
from typing import Any

from starlette.websockets import WebSocket


@dataclass
class Conn:
    ws: WebSocket
    user_id: uuid.UUID
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)


class ConnectionManager:
    def __init__(self) -> None:
        self._rooms: dict[str, dict[WebSocket, Conn]] = {}
        self._room_lock = asyncio.Lock()

    async def connect(self, session_id: str, ws: WebSocket, user_id: uuid.UUID) -> Conn:
        conn = Conn(ws=ws, user_id=user_id)
        async with self._room_lock:
            self._rooms.setdefault(session_id, {})[ws] = conn
        return conn

    async def disconnect(self, session_id: str, ws: WebSocket) -> None:
        async with self._room_lock:
            room = self._rooms.get(session_id)
            if room:
                room.pop(ws, None)
                if not room:
                    self._rooms.pop(session_id, None)

    async def send(self, conn: Conn, message: dict[str, Any]) -> bool:
        try:
            async with conn.lock:
                await conn.ws.send_json(message)
            return True
        except Exception:
            return False

    async def broadcast(self, session_id: str, message: dict[str, Any]) -> int:
        async with self._room_lock:
            room = list(self._rooms.get(session_id, {}).values())
        delivered = 0
        for conn in room:
            if await self.send(conn, message):
                delivered += 1
        return delivered

    def audience(self, session_id: str) -> list[uuid.UUID]:
        return [c.user_id for c in self._rooms.get(session_id, {}).values()]


manager = ConnectionManager()
