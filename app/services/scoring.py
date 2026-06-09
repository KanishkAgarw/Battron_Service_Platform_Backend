"""Battron scoring engine — the authoritative source of truth.

This logic previously lived in the frontend; the backend now owns it. Every
weight and threshold is a named module-level constant so the rules are auditable
in one place. ``derive_and_score`` is a *pure* function — it performs no I/O. The
create/update transaction (added later) is responsible for persisting the result
onto the job row and appending a ``job_score_history`` record.
"""
from __future__ import annotations

import math
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Any

# ---------------------------------------------------------------------------
# Named weights & thresholds (authoritative)
# ---------------------------------------------------------------------------
# Composite score weights — must sum to 1.0.
SOH_WEIGHT = 0.62
BAL_WEIGHT = 0.22
FAULT_WEIGHT = 0.16

# A selected safety visual chip caps the score at this value.
SAFETY_SCORE_CAP = 55

# Estimated range divisor (Wh-per-km style factor used by the frontend).
RANGE_DIVISOR = 55

# Balance score: default when no delta-V is known, then a descending ladder by
# delta-V (millivolts) breakpoint.
BAL_DEFAULT = 70
BAL_LADDER: tuple[tuple[int, int], ...] = (
    # (dv_mv_strictly_below, balance_score)
    (30, 100),
    (60, 82),
    (100, 62),
    (200, 38),
)
BAL_FLOOR = 15  # dv >= 200 mV

# Fault score by outcome / root cause.
FAULT_DEFAULT = 100
FAULT_OUTCOME_BER = 10  # Beyond economic repair / Warranty rejected
FAULT_OUTCOMES_BER = {"Beyond economic repair", "Warranty rejected"}

FAULT_BY_ROOT_CAUSE: dict[str, int] = {
    "Water ingress": 25,
    "Thermal": 25,
    "Dead / shorted cell": 55,
    "BMS fault": 68,
    "Cell imbalance": 80,
    "Connector / Wiring": 80,
    "Mechanical": 80,
    "Charger / Usage": 80,
    "Cell degradation": 72,
}

# Grade thresholds (inclusive lower bounds).
GRADE_A_MIN = 85
GRADE_B_MIN = 70
GRADE_C_MIN = 50

# Resale multipliers by grade.
RESALE_MULTIPLIER: dict[str, float] = {
    "A": 0.60,
    "B": 0.45,
    "C": 0.25,
    "D": 0.05,
}

# Underwriting flag by grade.
UNDERWRITING_BY_GRADE: dict[str, str] = {
    "A": "ok",
    "B": "ok",
    "C": "warn",
    "D": "bad",
}


# ---------------------------------------------------------------------------
# Result container
# ---------------------------------------------------------------------------
@dataclass
class DerivedResult:
    """All derived fields produced by :func:`derive_and_score`."""

    sag_v: float | None = None
    dv_bms_mv: int | None = None
    dv_before_mv: int | None = None
    dv_after_mv: int | None = None
    soh_incoming: float | None = None
    soh_after: float | None = None
    soh_gain: float | None = None
    warranty_status: str | None = None
    tat_minutes: int | None = None
    est_range_km: int | None = None
    safety_flag: bool = False
    score: int | None = None
    grade: str | None = None
    resale_value: float | None = None
    resale_fit: bool | None = None
    underwriting_flag: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------
def _num(value: Any) -> float | None:
    """Coerce to float, returning None for missing / unparseable values."""
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _jsround(value: float) -> int:
    """Round half-up toward +infinity, matching JavaScript ``Math.round``."""
    return math.floor(value + 0.5)


def _first_not_none(values: Iterable[Any]) -> Any:
    """Return the first value that is not ``None`` (0 is kept)."""
    for v in values:
        if v is not None:
            return v
    return None


def _first_truthy(values: Iterable[Any]) -> Any:
    """Return the first truthy value (JS ``a || b || c`` semantics — 0/None skipped)."""
    for v in values:
        if v:
            return v
    return None


def _clean_voltages(readings: Sequence[Any] | None) -> list[float]:
    """Keep only numeric voltage readings."""
    if not readings:
        return []
    out: list[float] = []
    for r in readings:
        n = _num(r)
        if n is not None:
            out.append(n)
    return out


def _is_safety_chip(chip: Any) -> bool:
    """Read the ``is_safety`` flag from a chip object, dict, or ORM row."""
    if chip is None:
        return False
    if isinstance(chip, Mapping):
        return bool(chip.get("is_safety"))
    return bool(getattr(chip, "is_safety", False))


def _dv_mv(readings: list[float]) -> int | None:
    """Delta-V in millivolts for a list of cell voltages (None if < 2 readings)."""
    if len(readings) < 2:
        return None
    return _jsround((max(readings) - min(readings)) * 1000)


# ---------------------------------------------------------------------------
# Core engine
# ---------------------------------------------------------------------------
def derive_and_score(
    job_inputs: Mapping[str, Any],
    cells_before: Sequence[Any] | None = None,
    cells_after: Sequence[Any] | None = None,
    selected_visual_chips: Iterable[Any] | None = None,
) -> DerivedResult:
    """Compute every derived field + score for a job.

    Args:
        job_inputs: Flat mapping of raw job fields (see DDL column names).
        cells_before: Per-cell voltages measured before work.
        cells_after: Per-cell voltages measured after work.
        selected_visual_chips: Visual chips chosen on this job; any with
            ``is_safety`` truthy trips the safety cap.

    Returns:
        A :class:`DerivedResult` with all computed fields.
    """
    g = job_inputs.get
    result = DerivedResult()

    # --- raw numeric inputs -------------------------------------------------
    rest_v = _num(g("rest_v"))
    load_v = _num(g("load_v"))
    max_cell_v = _num(g("max_cell_v"))
    min_cell_v = _num(g("min_cell_v"))
    measured_ah = _num(g("measured_ah"))
    final_ah = _num(g("final_ah"))
    rated_ah = _num(g("rated_ah"))
    bms_soh = _num(g("bms_soh"))
    pack_voltage = _num(g("pack_voltage"))
    age_months = _num(g("age_months"))
    orig_warranty_months = _num(g("orig_warranty_months"))

    before = _clean_voltages(cells_before)
    after = _clean_voltages(cells_after)

    # --- voltage sag --------------------------------------------------------
    if rest_v is not None and load_v is not None:
        result.sag_v = rest_v - load_v

    # --- delta-V (BMS reported + per-cell grids) ---------------------------
    if max_cell_v is not None and min_cell_v is not None:
        result.dv_bms_mv = _jsround((max_cell_v - min_cell_v) * 1000)
    result.dv_before_mv = _dv_mv(before)
    result.dv_after_mv = _dv_mv(after)

    # --- state of health ----------------------------------------------------
    if measured_ah is not None and rated_ah:
        result.soh_incoming = measured_ah / rated_ah * 100
    if final_ah is not None and rated_ah:
        result.soh_after = final_ah / rated_ah * 100
    if result.soh_after is not None and result.soh_incoming is not None:
        result.soh_gain = result.soh_after - result.soh_incoming

    # --- warranty -----------------------------------------------------------
    if age_months is not None and orig_warranty_months is not None:
        if age_months <= orig_warranty_months:
            remaining = _jsround(orig_warranty_months - age_months)
            result.warranty_status = f"In warranty ({remaining} mo left)"
        else:
            result.warranty_status = "Out of warranty"

    # --- estimated range ----------------------------------------------------
    use_soh = _first_truthy([result.soh_after, result.soh_incoming])
    use_ah = _first_truthy([final_ah, measured_ah, rated_ah])
    if pack_voltage and use_ah and use_soh:
        result.est_range_km = _jsround(pack_voltage * use_ah * (use_soh / 100) / RANGE_DIVISOR)

    # --- turnaround time ----------------------------------------------------
    date_in = _coerce_dt(g("date_in"))
    date_out = _coerce_dt(g("date_out"))
    if date_in is not None and date_out is not None:
        minutes = _jsround((date_out - date_in).total_seconds() / 60)
        if minutes >= 0:
            result.tat_minutes = minutes

    # --- score components ---------------------------------------------------
    soh = _first_truthy([result.soh_after, result.soh_incoming, bms_soh]) or 0
    dv = _first_not_none([result.dv_after_mv, result.dv_bms_mv, result.dv_before_mv])
    bal = _balance_score(dv)
    fault = _fault_score(g("outcome"), g("root_cause"))

    safety_flag = any(_is_safety_chip(c) for c in (selected_visual_chips or []))
    result.safety_flag = safety_flag

    raw_score = _jsround(SOH_WEIGHT * soh + BAL_WEIGHT * bal + FAULT_WEIGHT * fault)
    if safety_flag:
        raw_score = min(raw_score, SAFETY_SCORE_CAP)
    score = max(0, min(100, raw_score))
    result.score = score

    # --- grade / resale / underwriting -------------------------------------
    grade = _grade_for(score)
    result.grade = grade

    new_price = _num(g("new_battery_price"))
    if new_price:
        result.resale_value = _jsround(new_price * RESALE_MULTIPLIER[grade])

    result.resale_fit = grade in {"A", "B"} and not safety_flag
    result.underwriting_flag = UNDERWRITING_BY_GRADE[grade]

    return result


def _balance_score(dv_mv: int | None) -> int:
    if dv_mv is None:
        return BAL_DEFAULT
    for threshold, value in BAL_LADDER:
        if dv_mv < threshold:
            return value
    return BAL_FLOOR


def _fault_score(outcome: Any, root_cause: Any) -> int:
    if outcome in FAULT_OUTCOMES_BER:
        return FAULT_OUTCOME_BER
    if root_cause in FAULT_BY_ROOT_CAUSE:
        return FAULT_BY_ROOT_CAUSE[root_cause]
    return FAULT_DEFAULT


def _grade_for(score: int) -> str:
    if score >= GRADE_A_MIN:
        return "A"
    if score >= GRADE_B_MIN:
        return "B"
    if score >= GRADE_C_MIN:
        return "C"
    return "D"


def _coerce_dt(value: Any) -> datetime | None:
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value)
        except ValueError:
            return None
    return None
