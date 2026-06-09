"""Idempotent admin bootstrap from environment variables.

Creates (or reactivates) the admin user defined by ``BOOTSTRAP_ADMIN_*`` in the
environment / .env file. Safe to re-run. Skips quietly if no email is set.

Run with:  python -m app.seed.bootstrap_admin
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.db import SessionLocal
from app.core.security import hash_password
from app.models.enums import UserRole
from app.models.user import User


def bootstrap_admin(db: Session) -> str:
    """Ensure the bootstrap admin user exists. Returns a status message."""
    email = (settings.bootstrap_admin_email or "").strip()
    if not email:
        return "BOOTSTRAP_ADMIN_EMAIL not set — skipping admin bootstrap."

    password = settings.bootstrap_admin_password
    if not password:
        return "BOOTSTRAP_ADMIN_PASSWORD not set — skipping admin bootstrap."

    existing = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if existing is not None:
        existing.role = UserRole.admin
        existing.is_active = True
        db.commit()
        return f"Admin '{email}' already exists — ensured role=admin, active."

    db.add(
        User(
            full_name=settings.bootstrap_admin_name or "Battron Admin",
            email=email,
            password_hash=hash_password(password),
            role=UserRole.admin,
            is_active=True,
        )
    )
    db.commit()
    return f"Admin '{email}' created."


def main() -> None:
    db = SessionLocal()
    try:
        print(bootstrap_admin(db))
    finally:
        db.close()


if __name__ == "__main__":
    main()
