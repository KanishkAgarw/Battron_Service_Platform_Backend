"""Authentication schemas."""
from __future__ import annotations

from pydantic import BaseModel, EmailStr

from app.schemas.user import UserRead


class LoginRequest(BaseModel):
    """JSON login payload (email + password)."""

    email: EmailStr
    password: str


class Token(BaseModel):
    """OAuth2-style bearer token response with the authenticated user attached."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds until expiry
    user: UserRead
