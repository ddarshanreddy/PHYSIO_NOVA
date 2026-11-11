"""Auth request/response schemas (frontend camelCase contract)."""

from __future__ import annotations

import re
from typing import Literal

from pydantic import Field, field_validator

from app.schemas.common import CamelModel

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _check_email(v: str) -> str:
    v = v.strip().lower()
    if not EMAIL_RE.match(v):
        raise ValueError("Enter a valid email address")
    return v


class RegisterPatientRequest(CamelModel):
    full_name: str = Field(min_length=2, max_length=255)
    email: str
    password: str = Field(min_length=8, max_length=128)
    phone: str | None = Field(default=None, max_length=40)
    age: int | None = Field(default=None, ge=0, le=120)
    gender: str | None = Field(default=None, max_length=40)
    emergency_contact: str | None = Field(default=None, max_length=255)
    medical_history_notes: str | None = Field(default=None, max_length=4000)
    disclaimer_accepted: bool = False

    _normalize_email = field_validator("email")(_check_email)


class RegisterDoctorRequest(CamelModel):
    full_name: str = Field(min_length=2, max_length=255)
    email: str
    password: str = Field(min_length=8, max_length=128)
    phone: str | None = Field(default=None, max_length=40)
    qualification: str = Field(min_length=2, max_length=255)
    registration_number: str = Field(min_length=2, max_length=100)
    specialization: str = Field(min_length=2, max_length=255)
    experience_years: int = Field(default=0, ge=0, le=60)
    clinic_name: str | None = Field(default=None, max_length=255)
    disclaimer_accepted: bool = False

    _normalize_email = field_validator("email")(_check_email)


class LoginRequest(CamelModel):
    email: str
    password: str = Field(min_length=1, max_length=128)

    _normalize_email = field_validator("email")(_check_email)


class ForgotPasswordRequest(CamelModel):
    email: str

    _normalize_email = field_validator("email")(_check_email)


class ResetPasswordRequest(CamelModel):
    token: str = Field(min_length=16, max_length=256)
    new_password: str = Field(min_length=8, max_length=128)


class TokenPair(CamelModel):
    """Internal helper for cookie issuance responses."""

    access_token: str
    refresh_token: str
    expires_in: int
    user_id: str
    role: Literal["patient", "doctor", "admin"]
