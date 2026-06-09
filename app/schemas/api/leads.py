"""Leads / job list API schemas."""
from __future__ import annotations

from pydantic import BaseModel


class Lead(BaseModel):
    jcno: str
    customer: str
    mobile: str
    vehicle: str
    reg: str
    channel: str
    status: str
    soh: str
    score: int
    grade: str
    grade_color: str
    complaints: str
    date_in: str
    technician: str


class LeadListStats(BaseModel):
    total: int
    done: int
    draft: int


class JobListResponse(BaseModel):
    items: list[Lead]
    stats: LeadListStats
    total: int
    page: int
    page_size: int


class LeadsResponse(BaseModel):
    items: list[Lead]
    stats: LeadListStats
