"""Authentication — JSON login, logout, me (frontend contract)."""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.db import get_db
from app.core.exceptions import APIError, invalid_credentials, validation_error
from app.core.security import (
    create_access_token,
    decode_access_token,
    get_current_active_user,
    hash_password,
    oauth2_scheme,
    verify_password,
)
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.api.auth import (
    AuthUser,
    LoginRequest,
    LoginResponse,
    MeResponse,
    RegisterRequest,
)

router = APIRouter(prefix="/auth", tags=["auth"])


def _auth_user(user: User) -> AuthUser:
    return AuthUser(email=user.email, name=user.full_name, role=user.role.value)


def _authenticate(db: Session, email: str, password: str) -> User:
    normalized = email.strip().lower()
    user = db.execute(select(User).where(User.email == normalized)).scalar_one_or_none()
    if user is None or not verify_password(password, user.password_hash):
        raise invalid_credentials()
    if not user.is_active:
        raise APIError(status.HTTP_403_FORBIDDEN, "Inactive user", code="FORBIDDEN")
    return user


def _issue_token(user: User) -> LoginResponse:
    ttl_minutes = settings.access_token_ttl_minutes
    token = create_access_token(
        user.id, extra_claims={"email": user.email, "role": user.role.value}
    )
    return LoginResponse(
        access_token=token,
        token_type="bearer",
        expires_in=ttl_minutes * 60,
        user=_auth_user(user),
    )


@router.post("/register", response_model=LoginResponse, status_code=status.HTTP_201_CREATED)
def register(body: RegisterRequest, db: Session = Depends(get_db)) -> LoginResponse:
    """Create a new technician account and return a login token."""
    email = body.email.strip().lower()
    existing = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if existing is not None:
        raise validation_error("Email already registered", code="EMAIL_ALREADY_EXISTS")

    user = User(
        full_name=body.name,
        email=email,
        password_hash=hash_password(body.password),
        role=UserRole.technician,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return _issue_token(user)


@router.post("/login", response_model=LoginResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)) -> LoginResponse:
    user = _authenticate(db, body.email, body.password)
    return _issue_token(user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(_token: str = Depends(oauth2_scheme)) -> Response:
    """Stateless JWT logout — client discards the token."""
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me", response_model=MeResponse)
def read_me(
    token: str = Depends(oauth2_scheme),
    current_user: User = Depends(get_current_active_user),
) -> MeResponse:
    claims = decode_access_token(token)
    iat = claims.get("iat")
    logged_in_at = (
        datetime.fromtimestamp(int(iat), tz=timezone.utc)
        if iat is not None
        else datetime.now(timezone.utc)
    )
    return MeResponse(
        email=current_user.email,
        name=current_user.full_name,
        role=current_user.role.value,
        logged_in_at=logged_in_at,
    )
