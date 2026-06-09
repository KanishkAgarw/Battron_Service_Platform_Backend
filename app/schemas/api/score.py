"""Score API schemas."""
from __future__ import annotations

from pydantic import BaseModel


class UnderwritingFlag(BaseModel):
    text: str
    flag: str  # ok | warn | bad


class ResaleFlag(BaseModel):
    text: str
    flag: str  # ok | bad


class ScoreResult(BaseModel):
    soh: int
    dv: int | None
    score: int
    grade: str
    grade_color: str
    resale: str
    fit_for_resale: bool
    safety: bool
    range: str
    underwriting: UnderwritingFlag
    resale_flag: ResaleFlag
    outcome_line: str = ""
