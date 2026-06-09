"""Auth registration schema tests."""
from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.schemas.api.auth import RegisterRequest


def test_register_requires_min_password_length():
    with pytest.raises(ValidationError):
        RegisterRequest(name="Amit", email="amit@example.com", password="short")


def test_register_accepts_valid_payload():
    req = RegisterRequest(name="Amit Kumar", email="amit@example.com", password="secret123")
    assert req.name == "Amit Kumar"
