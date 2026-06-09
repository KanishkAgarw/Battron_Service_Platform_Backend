"""Auth API schemas (frontend contract)."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RegisterRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        return value.strip()


class AuthUser(BaseModel):
    email: EmailStr
    name: str
    role: str  # "admin" | "technician"


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: AuthUser


class MeResponse(BaseModel):
    email: EmailStr
    name: str
    role: str
    logged_in_at: datetime = Field(description="Token issued-at (UTC ISO-8601)")
