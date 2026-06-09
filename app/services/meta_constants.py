"""Static dropdown values and presentation constants for the API contract."""
from __future__ import annotations

CHANNEL_OPTIONS = [
    "Walk-in repair (driver)",
    "OEM / Dealer warranty",
    "Fleet / B2B",
]

FINANCED_OPTIONS = ["Unknown", "Yes", "No"]

CHEMISTRY_OPTIONS = ["LFP", "NMC", "Lead-acid"]

REACHED_FULL_OPTIONS = ["—", "Yes", "No"]

SUBSYSTEM_OPTIONS = [
    "—",
    "Cells",
    "BMS",
    "Connector / Wiring",
    "Charger / Usage",
    "Mechanical",
    "Thermal",
    "Unknown",
]

ROOT_CAUSE_OPTIONS = [
    "—",
    "Cell degradation",
    "Cell imbalance",
    "Dead / shorted cell",
    "BMS fault",
    "Connector / Wiring",
    "Water ingress",
    "Thermal",
    "Mechanical",
    "Charger / Usage",
]

OUTCOME_OPTIONS = [
    "—",
    "Revived to spec",
    "Partially recovered",
    "Beyond economic repair",
    "Warranty rejected",
    "Customer declined",
]

GRADE_COLORS: dict[str, str] = {
    "A": "#7bed9f",
    "B": "#cfe35a",
    "C": "#feca57",
    "D": "#ff6b6b",
}

UNDERWRITING_TEXT: dict[str, str] = {
    "ok": "Healthy collateral — low default risk",
    "warn": "Moderate risk — review before financing",
    "bad": "High default risk — not recommended for collateral",
}

RESALE_OK_TEXT = "✓ Fit for resale / second-life"
RESALE_BAD_TEXT = "✗ Not fit for resale / second-life"

VIS_SAFETY_LABELS = frozenset(
    {
        "Swelling / bulging",
        "Leakage / electrolyte",
        "Burnt / melted connector",
        "Water ingress marks",
    }
)
