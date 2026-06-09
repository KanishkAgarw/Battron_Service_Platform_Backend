"""Job card persistence using normalized tables (matches battron_ddl.sql)."""
from __future__ import annotations

import random
from datetime import datetime

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.exceptions import not_found, validation_error
from app.models.enums import JobStatus
from app.models.job import Job
from app.models.job_score_history import JobScoreHistory
from app.models.user import User
from app.schemas.api.job_card import (
    CreateJobResponse,
    JobCard,
    JobCardComputed,
    JobFields,
    SaveJobResponse,
)
from app.schemas.api.leads import JobListResponse, Lead, LeadListStats
from app.services.job_calc import _parse_dt, format_date_in_display, recalc_job_card
from app.services.job_mapper import (
    frontend_status_to_db,
    job_to_card,
    load_job,
    persist_card,
    technician_name,
)
from app.services.meta_constants import CHANNEL_OPTIONS
from app.services.score_presenter import score_from_job_card


def generate_jcno(db: Session) -> str:
    prefix = datetime.now().strftime("BTN-%y%m%d-")
    for _ in range(100):
        candidate = f"{prefix}{random.randint(100, 999)}"
        exists = db.execute(select(Job.id).where(Job.jcno == candidate)).first()
        if exists is None:
            return candidate
    raise RuntimeError("Could not generate unique jcno")


def default_job_fields(user: User, partial: JobFields | None = None) -> JobFields:
    now = datetime.now()
    fields = JobFields(
        jcno="",
        datein=now.strftime("%Y-%m-%dT%H:%M"),
        channel=CHANNEL_OPTIONS[0],
        tech=user.full_name,
        financed="Unknown",
        chem="LFP",
        reachedfull="—",
        subsystem="—",
        rootcause="—",
        outcome="—",
    )
    if partial:
        for key, value in partial.model_dump(exclude_unset=True).items():
            if value not in (None, ""):
                setattr(fields, key, value)
    return fields


def _get_user_draft(db: Session, user_id: int) -> Job | None:
    return db.execute(
        select(Job)
        .where(Job.created_by == user_id, Job.status == JobStatus.draft)
        .order_by(Job.updated_at.desc())
    ).scalar_one_or_none()


def _delete_user_draft(db: Session, user_id: int) -> None:
    draft = _get_user_draft(db, user_id)
    if draft is not None:
        db.delete(draft)


def _job_to_computed(db: Session, job: Job) -> JobCardComputed:
    card = job_to_card(job, technician_name(db, job))
    card, status, done, _ = recalc_job_card(card)
    return JobCardComputed(job=card, status=status, done=done)


def create_new_job(db: Session, user: User, partial: JobFields | None = None) -> CreateJobResponse:
    _delete_user_draft(db, user.id)
    fields = default_job_fields(user, partial)
    fields.jcno = generate_jcno(db)
    card = JobCard(fields=fields)

    job = Job(jcno=fields.jcno, created_by=user.id)
    db.add(job)
    db.flush()
    card, status, done, _ = persist_card(db, job, card, user, JobStatus.draft)
    db.commit()

    return CreateJobResponse(job=card, status=status, done=done)


def get_current_draft(db: Session, user_id: int) -> JobCardComputed:
    draft = _get_user_draft(db, user_id)
    if draft is None:
        raise not_found("No current draft", code="NO_DRAFT")
    job = load_job(db, draft.jcno)
    assert job is not None
    return _job_to_computed(db, job)


def save_current_draft(db: Session, user_id: int, user: User, card: JobCard) -> JobCardComputed:
    job = _get_user_draft(db, user_id)
    if job is None:
        job = Job(jcno=card.fields.jcno or generate_jcno(db), created_by=user_id)
        db.add(job)
        db.flush()
    card, status, done, _ = persist_card(db, job, card, user, JobStatus.draft)
    db.commit()
    db.refresh(job)
    return JobCardComputed(job=card, status=status, done=done)


def delete_current_draft(db: Session, user_id: int) -> None:
    _delete_user_draft(db, user_id)
    db.commit()


def save_job_by_jcno(db: Session, user: User, jcno: str, card: JobCard) -> SaveJobResponse:
    if card.fields.jcno != jcno:
        raise validation_error("jcno mismatch", code="VALIDATION_ERROR")

    card, frontend_status, done, derived = recalc_job_card(card)
    db_status = frontend_status_to_db(frontend_status)

    job = load_job(db, jcno)
    if job is None:
        job = Job(jcno=jcno, created_by=user.id)
        db.add(job)
        db.flush()

    card, frontend_status, done, derived = persist_card(db, job, card, user, db_status)

    db.add(
        JobScoreHistory(
            job_id=job.id,
            score=derived.score,
            grade=derived.grade,
            soh=derived.soh_after or derived.soh_incoming,
            dv_mv=derived.dv_after_mv or derived.dv_bms_mv or derived.dv_before_mv,
            resale_value=derived.resale_value,
            safety_flag=derived.safety_flag,
        )
    )
    db.commit()
    db.refresh(job)

    total = db.scalar(
        select(func.count()).select_from(Job).where(Job.status != JobStatus.draft)
    ) or 0
    return SaveJobResponse(
        job=JobCardComputed(job=card, status=frontend_status, done=done),
        total_saved=total,
    )


def get_job_by_jcno(db: Session, jcno: str) -> JobCardComputed:
    job = load_job(db, jcno)
    if job is None:
        raise not_found(f"Job {jcno} not found")
    return _job_to_computed(db, job)


def delete_job_by_jcno(db: Session, jcno: str) -> None:
    job = load_job(db, jcno)
    if job is None:
        raise not_found(f"Job {jcno} not found")
    db.delete(job)
    db.commit()


def _job_to_lead(db: Session, job: Job) -> Lead:
    card = job_to_card(job, technician_name(db, job))
    card, status, _, _ = recalc_job_card(card)
    score = score_from_job_card(card)
    soh_pct = card.fields.sohafter or card.fields.soh or "—"
    soh_display = f"{soh_pct}%" if soh_pct and not soh_pct.endswith("%") else (soh_pct or "—")

    return Lead(
        jcno=job.jcno,
        customer=card.fields.cust or "",
        mobile=card.fields.mobile or "",
        vehicle=card.fields.vmodel or "",
        reg=card.fields.vreg or "",
        channel=card.fields.channel or "",
        status=status,
        soh=soh_display,
        score=score.score,
        grade=score.grade,
        grade_color=score.grade_color,
        complaints=", ".join(card.complaints),
        date_in=format_date_in_display(job.date_in or _parse_dt(card.fields.datein)),
        technician=card.fields.tech or "",
    )


def list_jobs(
    db: Session,
    *,
    search: str = "",
    status: str | None = None,
    page: int = 1,
    page_size: int = 50,
) -> JobListResponse:
    filters = [Job.status != JobStatus.draft]

    if status:
        if status.lower() == "done":
            filters.append(Job.status == JobStatus.done)
        elif status.lower() == "draft":
            filters.append(Job.status == JobStatus.in_progress)

    if search.strip():
        term = f"%{search.strip()}%"
        filters.append(
            or_(
                Job.jcno.like(term),
                Job.customer_name.like(term),
                Job.mobile.like(term),
                Job.vehicle_reg.like(term),
                Job.vehicle_model.like(term),
            )
        )

    count_stmt = select(func.count()).select_from(Job)
    for f in filters:
        count_stmt = count_stmt.where(f)
    total = db.scalar(count_stmt) or 0

    query = select(Job).order_by(Job.updated_at.desc())
    for f in filters:
        query = query.where(f)

    all_jobs = db.scalars(query).all()
    stats = LeadListStats(
        total=len(all_jobs),
        done=sum(1 for j in all_jobs if j.status == JobStatus.done),
        draft=sum(1 for j in all_jobs if j.status == JobStatus.in_progress),
    )

    offset = max(page - 1, 0) * page_size
    page_jobs = all_jobs[offset : offset + page_size]
    items = [_job_to_lead(db, j) for j in page_jobs]

    return JobListResponse(
        items=items,
        stats=stats,
        total=total,
        page=page,
        page_size=page_size,
    )


def build_share_job_text(card: JobCard) -> str:
    f = card.fields
    lines = [
        f"Battron Job Card {f.jcno}",
        f"Customer: {f.cust}",
        f"Mobile: {f.mobile}",
        f"Vehicle: {f.vmodel} ({f.vreg})",
        f"Channel: {f.channel}",
    ]
    if card.complaints:
        lines.append(f"Complaints: {', '.join(card.complaints)}")
    return "\n".join(lines)


def build_share_score_text(card: JobCard) -> str:
    score = score_from_job_card(card)
    lines = [
        "*Battron Battery Score*",
        f"Job: {card.fields.jcno}",
        f"Score: {score.score} (Grade {score.grade})",
        f"SoH: {score.soh}%",
        f"Range: {score.range}",
        score.underwriting.text,
    ]
    return "\n".join(lines)


def whatsapp_url(text: str) -> str:
    from urllib.parse import quote

    return f"https://wa.me/?text={quote(text)}"
