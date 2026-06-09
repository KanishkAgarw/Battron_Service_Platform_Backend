"""HTTP exceptions with machine-readable error codes."""
from __future__ import annotations

from fastapi import HTTPException, status


class APIError(HTTPException):
    """Raise with ``detail`` and optional ``code`` for the frontend contract."""

    def __init__(
        self,
        status_code: int,
        detail: str,
        *,
        code: str | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(status_code=status_code, detail=detail, headers=headers)
        self.code = code


def unauthorized(detail: str = "Could not validate credentials", code: str = "UNAUTHORIZED") -> APIError:
    return APIError(
        status.HTTP_401_UNAUTHORIZED,
        detail,
        code=code,
        headers={"WWW-Authenticate": "Bearer"},
    )


def invalid_credentials() -> APIError:
    return APIError(
        status.HTTP_401_UNAUTHORIZED,
        "Invalid email or password",
        code="INVALID_CREDENTIALS",
        headers={"WWW-Authenticate": "Bearer"},
    )


def not_found(detail: str, code: str = "NOT_FOUND") -> APIError:
    return APIError(status.HTTP_404_NOT_FOUND, detail, code=code)


def validation_error(detail: str, code: str = "VALIDATION_ERROR") -> APIError:
    return APIError(status.HTTP_400_BAD_REQUEST, detail, code=code)
