"""Signed file downloads (no auth cookie required — the token IS the grant)."""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import FileResponse

from app.core.exceptions import NotFoundError
from app.services.storage import read_local, verify_signed_token

router = APIRouter(prefix="/files", tags=["files"])


@router.get("/{token}")
async def download(token: str):
    """Serve a stored object for a valid, unexpired signed token."""
    key = verify_signed_token(token)
    if key is None:
        raise NotFoundError("File not found or link expired")
    path, mime = read_local(key)
    return FileResponse(path, media_type=mime, filename=path.name)
