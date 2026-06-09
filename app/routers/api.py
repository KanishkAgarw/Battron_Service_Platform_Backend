"""Versioned API router — mount at ``/api/v1``."""
from __future__ import annotations

from fastapi import APIRouter

from app.routers import auth, jobs, leads, meta

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(meta.router)
api_router.include_router(jobs.router)
api_router.include_router(leads.router)
