"""Recompute readonly JobFields and derive scoring inputs (frontend calc.ts parity)."""
from __future__ import annotations

import math
from datetime import datetime
from typing import Any

from app.schemas.api.job_card import JobCard, JobFields
from app.services.meta_constants import VIS_SAFETY_LABELS
from app.services.scoring import DerivedResult, derive_and_score


def _num(value: Any) -> float | None:
    if value is None or value == "" or value == "—":
        return None
    try:
        return float(str(value).strip().replace(",", ""))
    except (TypeError, ValueError):
        return None


def _int(value: Any) -> int | None:
    n = _num(value)
    return int(n) if n is not None else None


def _parse_dt(value: str) -> datetime | None:
    if not value or value == "—":
        return None
    for fmt in ("%Y-%m-%dT%H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def _clean_cells(values: list[str]) -> list[float]:
    out: list[float] = []
    for v in values:
        n = _num(v)
        if n is not None:
            out.append(n)
    return out


def _format_sag(value: float | None) -> str:
    if value is None:
        return ""
    return f"{value:.2f} V"


def _format_pct(value: float | None) -> str:
    if value is None:
        return ""
    return str(int(round(value)))


def _format_soh_gain(value: float | None) -> str:
    if value is None:
        return ""
    rounded = int(round(value))
    if rounded > 0:
        return f"+{rounded} %"
    if rounded < 0:
        return f"{rounded} %"
    return "0 %"


def _format_tat(minutes: int | None) -> str:
    if minutes is None:
        return ""
    h = minutes // 60
    m = minutes % 60
    return f"{h}h {m}m"


def _format_km(value: int | None) -> str:
    if value is None:
        return ""
    return f"{value} km"


def _format_mv(value: int | None) -> str:
    if value is None:
        return ""
    return str(value)


def _dash(value: str | None) -> str | None:
    if value in (None, "", "—"):
        return None
    return value


def job_inputs_from_fields(fields: JobFields) -> dict[str, Any]:
    """Map frontend JobFields → flat inputs for ``derive_and_score``."""
    return {
        "rest_v": _num(fields.restv),
        "load_v": _num(fields.loadv),
        "max_cell_v": _num(fields.maxcellv),
        "min_cell_v": _num(fields.mincellv),
        "measured_ah": _num(fields.measah),
        "final_ah": _num(fields.finah),
        "rated_ah": _num(fields.ah),
        "bms_soh": _num(fields.bmssoh),
        "pack_voltage": _num(fields.volt),
        "age_months": _num(fields.age),
        "orig_warranty_months": _num(fields.origwarr),
        "root_cause": _dash(fields.rootcause),
        "outcome": _dash(fields.outcome),
        "new_battery_price": _num(fields.newprice),
        "date_in": _parse_dt(fields.datein),
        "date_out": _parse_dt(fields.dateout),
    }


def visual_safety_chips(visual: list[str]) -> list[dict[str, bool]]:
    return [{"is_safety": label in VIS_SAFETY_LABELS} for label in visual]


def recalc_job_card(card: JobCard) -> tuple[JobCard, str, bool, DerivedResult]:
    """Recompute readonly fields, status, and derived scoring snapshot."""
    inputs = job_inputs_from_fields(card.fields)
    derived = derive_and_score(
        inputs,
        cells_before=card.cb,
        cells_after=card.ca,
        selected_visual_chips=visual_safety_chips(card.visual),
    )

    f = card.fields.model_copy()
    f.sag = _format_sag(derived.sag_v)
    f.dvbms = _format_mv(derived.dv_bms_mv)
    f.dvbefore = _format_mv(derived.dv_before_mv)
    f.dvafter = _format_mv(derived.dv_after_mv)
    f.soh = _format_pct(derived.soh_incoming)
    f.sohbefore = _format_pct(derived.soh_incoming)
    f.sohafter = _format_pct(derived.soh_after)
    f.sohgain = _format_soh_gain(derived.soh_gain)
    f.warrstatus = derived.warranty_status or ""
    f.finrange = _format_km(derived.est_range_km)
    f.tat = _format_tat(derived.tat_minutes)

    date_in = _parse_dt(f.datein)
    date_out = _parse_dt(f.dateout)
    done = (
        date_in is not None
        and date_out is not None
        and derived.tat_minutes is not None
        and derived.tat_minutes >= 0
    )
    status = "Done" if done else "Draft"

    updated = card.model_copy(update={"fields": f})
    return updated, status, done, derived


def parse_score_soh(fields: JobFields) -> int:
    """Score modal SoH: sohafter ?? soh ?? bmssoh ?? 0."""
    for raw in (fields.sohafter, fields.soh, fields.bmssoh):
        n = _int(raw)
        if n is not None:
            return n
    return 0


def parse_score_dv(fields: JobFields) -> int | None:
    for raw in (fields.dvafter, fields.dvbms, fields.dvbefore):
        n = _int(raw)
        if n is not None:
            return n
    return None


def format_date_in_display(dt: datetime | None) -> str:
    if dt is None:
        return ""
    text = dt.strftime("%d %b, %I:%M %p")
    return text.replace("AM", "am").replace("PM", "pm").lstrip("0")


def js_round(value: float) -> int:
    return math.floor(value + 0.5)
