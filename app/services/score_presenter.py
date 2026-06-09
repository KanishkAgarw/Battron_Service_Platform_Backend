"""Build ScoreResult presentation from a recalculated JobCard."""
from __future__ import annotations

from app.schemas.api.job_card import JobCard
from app.schemas.api.score import ResaleFlag, ScoreResult, UnderwritingFlag
from app.services.job_calc import recalc_job_card
from app.services.meta_constants import (
    GRADE_COLORS,
    RESALE_BAD_TEXT,
    RESALE_OK_TEXT,
    UNDERWRITING_TEXT,
    VIS_SAFETY_LABELS,
)
from app.services.scoring import RESALE_MULTIPLIER, DerivedResult


def _format_inr(amount: float) -> str:
    return f"₹ {amount:,.0f}"


def _resale_display(derived: DerivedResult, grade: str, new_price: float | None) -> str:
    if derived.resale_value is not None:
        return _format_inr(float(derived.resale_value))
    if new_price:
        pct = int(RESALE_MULTIPLIER.get(grade, 0.05) * 100)
        return f"{pct}% of new"
    return ""


def score_from_job_card(card: JobCard) -> ScoreResult:
    """Compute Battron Score presentation for a job card."""
    updated, _status, _done, derived = recalc_job_card(card)
    grade = derived.grade or "D"
    grade_color = GRADE_COLORS.get(grade, GRADE_COLORS["D"])
    uw_flag = derived.underwriting_flag or "bad"
    fit = bool(derived.resale_fit)

    from app.services.job_calc import _num

    new_price = _num(updated.fields.newprice)
    range_text = updated.fields.finrange or (
        f"{derived.est_range_km} km" if derived.est_range_km is not None else ""
    )
    outcome = updated.fields.outcome
    outcome_line = "" if outcome in ("", "—") else outcome

    soh_val = derived.soh_after or derived.soh_incoming
    if soh_val is None:
        bmssoh = _num(updated.fields.bmssoh)
        soh_val = bmssoh or 0

    dv = derived.dv_after_mv if derived.dv_after_mv is not None else (
        derived.dv_bms_mv if derived.dv_bms_mv is not None else derived.dv_before_mv
    )

    return ScoreResult(
        soh=int(round(soh_val)) if soh_val else 0,
        dv=dv,
        score=derived.score or 0,
        grade=grade,
        grade_color=grade_color,
        resale=_resale_display(derived, grade, new_price),
        fit_for_resale=fit,
        safety=derived.safety_flag,
        range=range_text,
        underwriting=UnderwritingFlag(
            text=UNDERWRITING_TEXT.get(uw_flag, UNDERWRITING_TEXT["bad"]),
            flag=uw_flag,
        ),
        resale_flag=ResaleFlag(
            text=RESALE_OK_TEXT if fit else RESALE_BAD_TEXT,
            flag="ok" if fit else "bad",
        ),
        outcome_line=outcome_line,
    )


def safety_from_visual(visual: list[str]) -> bool:
    return any(v in VIS_SAFETY_LABELS for v in visual)
