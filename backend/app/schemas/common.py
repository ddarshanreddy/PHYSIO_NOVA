"""Envelope helpers + shared Pydantic base (camelCase on the wire)."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict, field_validator

T = TypeVar("T")


def to_camel(name: str) -> str:
    parts = name.split("_")
    return parts[0] + "".join(p.title() for p in parts[1:])


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class CamelModel(BaseModel):
    """snake_case Python fields, camelCase JSON — matches frontend types."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
        str_strip_whitespace=True,
    )

    def to_wire(self) -> dict[str, Any]:
        return self.model_dump(by_alias=True, exclude_none=False)


def ok(data: Any = None, message: str | None = None) -> dict[str, Any]:
    """Success envelope: {success, message?, data, timestamp}."""
    payload: dict[str, Any] = {"success": True, "data": data, "timestamp": now_iso()}
    if message is not None:
        payload["message"] = message
    return payload


def resource(name: str, value: Any, message: str | None = None) -> dict[str, Any]:
    """Single-resource payload: data={'<name>': value}."""
    if isinstance(value, BaseModel):
        value = value.to_wire()
    elif isinstance(value, list):
        value = [v.to_wire() if isinstance(v, BaseModel) else v for v in value]
    return ok({name: value}, message=message)


class HealthData(CamelModel):
    status: str
    service: str


class UUIDPath(CamelModel):
    """Base for path-id validation helpers."""

    id: uuid.UUID


class PaginationMeta(CamelModel):
    page: int
    page_size: int
    total: int
    total_pages: int


class PageOf(BaseModel, Generic[T]):
    items: list[T]
    page: int
    page_size: int
    total: int
    total_pages: int

    @field_validator("total_pages", mode="before")
    @classmethod
    def _compute(cls, v: Any) -> Any:
        return v


class ValidationErrorDetail(CamelModel):
    """422 detail item (matches FastAPI's shape closely enough for clients)."""

    loc: list[Any]
    msg: str
    type: str
