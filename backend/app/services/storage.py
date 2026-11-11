"""File storage abstraction: local disk (default) or S3-compatible backend.

- Server-side MIME/size re-validation (never trust the client).
- Files live OUTSIDE the web root under STORAGE_LOCAL_ROOT.
- Access via short-lived HMAC-signed URLs (no credentials in the URL).
"""

from __future__ import annotations

import hmac
import hashlib
import base64
import mimetypes
import os
import time
import uuid
from dataclasses import dataclass
from pathlib import Path

from app.core.config import settings
from app.core.exceptions import AppError, ValidationAppError


@dataclass
class StoredObject:
    key: str          # storage-relative key
    filename: str     # sanitized original name
    size_bytes: int
    mime_type: str


class FileTooLarge(AppError):
    def __init__(self, limit: int):
        super().__init__(
            f"File exceeds the {limit // (1024 * 1024)} MB limit",
            status_code=413,
            code="file_too_large",
        )


def _sniff(data: bytes) -> str | None:
    """Best-effort container sniffing (client MIME headers are untrusted)."""
    if data[:4] == b"\x1aE\xdf\xa3":  # EBML (webm/mkv)
        return "video/webm"
    if len(data) > 12 and data[4:8] == b"ftyp":  # ISO BMFF (mp4/mov)
        return "video/mp4"
    if data[:4] == b"RIFF" and data[8:12] == b"AVI ":  # AVI
        return "video/x-msvideo"
    if data[:3] == b"\xff\xd8\xff":  # JPEG
        return "image/jpeg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":  # PNG
        return "image/png"
    return None


def validate_video(filename: str, data: bytes, client_mime: str | None) -> str:
    if len(data) > settings.STORAGE_MAX_VIDEO_BYTES:
        raise FileTooLarge(settings.STORAGE_MAX_VIDEO_BYTES)
    if not data:
        raise ValidationAppError("Empty file")
    sniffed = _sniff(data)
    allowed = settings.STORAGE_ALLOWED_VIDEO_TYPES
    declared_ok = client_mime in allowed if client_mime else False
    sniffed_ok = sniffed in allowed if sniffed else False
    if not (declared_ok or sniffed_ok):
        raise ValidationAppError(
            "Unsupported video type — allowed: " + ", ".join(allowed)
        )
    if client_mime and client_mime.startswith("video/") and sniffed is None:
        # Declared video but container unrecognized — reject (defense in depth).
        raise ValidationAppError("Unrecognized video container")
    return client_mime or sniffed or "video/mp4"


def validate_image(filename: str, data: bytes, client_mime: str | None) -> str:
    if len(data) > settings.STORAGE_MAX_IMAGE_BYTES:
        raise FileTooLarge(settings.STORAGE_MAX_IMAGE_BYTES)
    if not data:
        raise ValidationAppError("Empty file")
    sniffed = _sniff(data)
    if sniffed not in ("image/jpeg", "image/png"):
        raise ValidationAppError("Only JPEG or PNG images are accepted")
    if client_mime and client_mime not in ("image/jpeg", "image/png"):
        raise ValidationAppError("Unsupported image MIME type")
    return sniffed or "image/jpeg"


def _sanitize(filename: str) -> str:
    name = os.path.basename(filename or "file").replace("\\", "/").split("/")[-1]
    keep = [c for c in name if c.isalnum() or c in ("-", "_", ".", " ")]
    return "".join(keep).strip() or "file"


def save_local(kind: str, filename: str, data: bytes, mime: str) -> StoredObject:
    """Write bytes under STORAGE_LOCAL_ROOT/<kind>/<uuid>/<name>."""
    root = Path(settings.STORAGE_LOCAL_ROOT).resolve()
    folder = root / kind / uuid.uuid4().hex
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / _sanitize(filename)
    target.write_bytes(data)
    key = f"{kind}/{folder.name}/{target.name}"
    return StoredObject(
        key=key,
        filename=target.name,
        size_bytes=len(data),
        mime_type=mime,
    )


def read_local(key: str) -> tuple[Path, str]:
    """Resolve a storage key safely (prevents path traversal)."""
    root = Path(settings.STORAGE_LOCAL_ROOT).resolve()
    path = (root / key).resolve()
    if not str(path).startswith(str(root)) or not path.is_file():
        from app.core.exceptions import NotFoundError

        raise NotFoundError("File not found")
    mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    return path, mime


# ---------------------------------------------------------------------------
# Signed URLs (time-limited, HMAC over the storage key)
# ---------------------------------------------------------------------------

def _sig(key: str, exp: int) -> str:
    msg = f"{key}:{exp}".encode("utf-8")
    digest = hmac.new(settings.JWT_SECRET_KEY.encode("utf-8"), msg, hashlib.sha256).digest()
    return base64.urlsafe_b64encode(digest).decode().rstrip("=")


def signed_url_for(key: str, expires_in: int | None = None) -> str:
    exp = int(time.time()) + (expires_in or settings.SIGNED_URL_EXPIRE_SECONDS)
    token = base64.urlsafe_b64encode(
        f"{key}:{exp}.{_sig(key, exp)}".encode("utf-8")
    ).decode().rstrip("=")
    return f"{settings.API_V1_STR}/files/{token}"


def verify_signed_token(token: str) -> str | None:
    """Return the storage key when the token is authentic and unexpired."""
    try:
        raw = base64.urlsafe_b64decode(token + "=" * (-len(token) % 4)).decode()
        head, sig = raw.rsplit(".", 1)
        key, exp_str = head.rsplit(":", 1)
        exp = int(exp_str)
    except Exception:
        return None
    if exp < time.time():
        return None
    if not hmac.compare_digest(
        sig + "=" * (-len(sig) % 4), _sig(key, exp) + "=" * (-len(_sig(key, exp)) % 4)
    ):
        return None
    return key


async def read_upload(upload, *, kind: str) -> tuple[bytes, str]:
    """Read an UploadFile with a hard cap (rejects before buffering too much)."""
    limit = (
        settings.STORAGE_MAX_VIDEO_BYTES
        if kind == "video"
        else settings.STORAGE_MAX_IMAGE_BYTES
    )
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await upload.read(1024 * 1024)
        if not chunk:
            break
        total += len(chunk)
        if total > limit:
            raise FileTooLarge(limit)
        chunks.append(chunk)
    return b"".join(chunks), (upload.content_type or "")
