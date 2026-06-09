"""Job cards, drafts, score preview, and share helpers."""
from __future__ import annotations

from fastapi import APIRouter, Body, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.security import get_current_active_user
from app.models.user import User
from app.schemas.api.job_card import (
    CreateJobRequest,
    CreateJobResponse,
    JobCard,
    JobCardComputed,
    SaveJobResponse,
)
from app.schemas.api.leads import JobListResponse
from app.schemas.api.score import ScoreResult
from app.schemas.api.share import ShareResponse
from app.services import job_service
from app.services.score_presenter import score_from_job_card

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.post("", response_model=CreateJobResponse, status_code=status.HTTP_201_CREATED)
def create_job(
    body: CreateJobRequest = Body(default_factory=CreateJobRequest),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user),
) -> CreateJobResponse:
    partial = body.fields if body else None
    return job_service.create_new_job(db, user, partial)


@router.get("/current", response_model=JobCardComputed)
def get_current(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user),
) -> JobCardComputed:
    return job_service.get_current_draft(db, user.id)


@router.put("/current", response_model=JobCardComputed)
def put_current(
    body: JobCard,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user),
) -> JobCardComputed:
    return job_service.save_current_draft(db, user.id, user, body)


@router.delete("/current", status_code=status.HTTP_204_NO_CONTENT)
def delete_current(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user),
) -> Response:
    job_service.delete_current_draft(db, user.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("", response_model=JobListResponse)
def list_jobs(
    search: str = Query(""),
    status: str | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user),
) -> JobListResponse:
    return job_service.list_jobs(db, search=search, status=status, page=page, page_size=page_size)


@router.post("/score/preview", response_model=ScoreResult)
def score_preview(
    body: JobCard,
    user: User = Depends(get_current_active_user),
) -> ScoreResult:
    return score_from_job_card(body)


@router.get("/{jcno}", response_model=JobCardComputed)
def get_job(
    jcno: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user),
) -> JobCardComputed:
    return job_service.get_job_by_jcno(db, jcno)


@router.put("/{jcno}", response_model=SaveJobResponse)
def save_job(
    jcno: str,
    body: JobCard,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user),
) -> SaveJobResponse:
    return job_service.save_job_by_jcno(db, user, jcno, body)


@router.delete("/{jcno}", status_code=status.HTTP_204_NO_CONTENT)
def delete_job(
    jcno: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user),
) -> Response:
    job_service.delete_job_by_jcno(db, jcno)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{jcno}/score", response_model=ScoreResult)
def get_job_score(
    jcno: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user),
) -> ScoreResult:
    computed = job_service.get_job_by_jcno(db, jcno)
    return score_from_job_card(computed.job)


@router.get("/{jcno}/share/job", response_model=ShareResponse)
def share_job(
    jcno: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user),
) -> ShareResponse:
    computed = job_service.get_job_by_jcno(db, jcno)
    text = job_service.build_share_job_text(computed.job)
    return ShareResponse(whatsapp_url=job_service.whatsapp_url(text), text=text)


@router.get("/{jcno}/share/score", response_model=ShareResponse)
def share_score(
    jcno: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_active_user),
) -> ShareResponse:
    computed = job_service.get_job_by_jcno(db, jcno)
    text = job_service.build_share_score_text(computed.job)
    return ShareResponse(whatsapp_url=job_service.whatsapp_url(text), text=text)
