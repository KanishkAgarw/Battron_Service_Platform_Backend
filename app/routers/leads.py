"""Leads dashboard list (thin wrapper over job list)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.security import get_current_active_user
from app.models.user import User
from app.schemas.api.leads import LeadsResponse
from app.services import job_service

router = APIRouter(prefix="/leads", tags=["leads"])


@router.get("", response_model=LeadsResponse)
def list_leads(
    search: str = Query(""),
    status: str | None = Query(None),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user),
) -> LeadsResponse:
    result = job_service.list_jobs(db, search=search, status=status, page=1, page_size=1000)
    return LeadsResponse(items=result.items, stats=result.stats)
