"""Unit tests for the authoritative scoring engine."""
from __future__ import annotations

from datetime import datetime

import pytest

from app.services.scoring import (
    BAL_DEFAULT,
    SAFETY_SCORE_CAP,
    derive_and_score,
)


class SafetyChip:
    def __init__(self, is_safety: bool):
        self.is_safety = is_safety


def test_full_grade_a_scenario():
    inputs = {
        "rest_v": 60,
        "load_v": 58,
        "max_cell_v": 3.31,
        "min_cell_v": 3.30,
        "measured_ah": 90,
        "final_ah": 95,
        "rated_ah": 100,
        "pack_voltage": 60,
        "age_months": 6,
        "orig_warranty_months": 24,
        "root_cause": "Cell degradation",
        "new_battery_price": 10000,
        "date_in": datetime(2026, 1, 1, 10, 0, 0),
        "date_out": datetime(2026, 1, 1, 12, 0, 0),
    }
    r = derive_and_score(inputs, cells_before=[3.20, 3.28], cells_after=[3.30, 3.31])

    assert r.sag_v == pytest.approx(2.0)
    assert r.dv_bms_mv == 10
    assert r.dv_before_mv == 80
    assert r.dv_after_mv == 10
    assert r.soh_incoming == pytest.approx(90.0)
    assert r.soh_after == pytest.approx(95.0)
    assert r.soh_gain == pytest.approx(5.0)
    assert r.warranty_status == "In warranty (18 mo left)"
    assert r.tat_minutes == 120
    assert r.est_range_km == 98
    assert r.safety_flag is False
    # 0.62*95 + 0.22*100 + 0.16*72 = 92.42 -> 92
    assert r.score == 92
    assert r.grade == "A"
    assert r.resale_value == 6000  # 10000 * 0.60
    assert r.resale_fit is True
    assert r.underwriting_flag == "ok"


def test_safety_chip_caps_score():
    inputs = {
        "measured_ah": 95,
        "final_ah": 98,
        "rated_ah": 100,
        "max_cell_v": 3.30,
        "min_cell_v": 3.29,  # dv ~10 -> bal 100
        "root_cause": "Cell degradation",
    }
    # Without safety chip the score is high...
    base = derive_and_score(inputs, selected_visual_chips=[SafetyChip(False)])
    assert base.score > SAFETY_SCORE_CAP

    capped = derive_and_score(inputs, selected_visual_chips=[SafetyChip(True)])
    assert capped.safety_flag is True
    assert capped.score == SAFETY_SCORE_CAP
    assert capped.resale_fit is False  # safety flag forbids resale fit


def test_safety_chip_accepts_dict_form():
    inputs = {"final_ah": 90, "rated_ah": 100, "root_cause": "Cell degradation"}
    r = derive_and_score(inputs, selected_visual_chips=[{"is_safety": True}])
    assert r.safety_flag is True
    assert r.score <= SAFETY_SCORE_CAP


def test_ber_outcome_drops_fault():
    inputs = {
        "final_ah": 90,
        "rated_ah": 100,
        "max_cell_v": 3.30,
        "min_cell_v": 3.29,
        "outcome": "Beyond economic repair",
        "root_cause": "Cell degradation",  # outcome takes precedence
    }
    r = derive_and_score(inputs)
    # 0.62*90 + 0.22*100 + 0.16*10 = 55.8 + 22 + 1.6 = 79.4 -> 79
    assert r.score == 79


@pytest.mark.parametrize(
    "dv_pair,expected_bal",
    [
        ((3.300, 3.310), 100),  # 10 mV  -> <30
        ((3.300, 3.345), 82),   # 45 mV  -> <60
        ((3.300, 3.380), 62),   # 80 mV  -> <100
        ((3.300, 3.450), 38),   # 150 mV -> <200
        ((3.300, 3.560), 15),   # 260 mV -> >=200
    ],
)
def test_balance_ladder(dv_pair, expected_bal):
    lo, hi = dv_pair
    inputs = {
        "final_ah": 0,  # soh falsy -> soh component 0, isolates balance contribution
        "rated_ah": 100,
        "min_cell_v": lo,
        "max_cell_v": hi,
        "root_cause": "__nonexistent__",  # fault default 100
    }
    r = derive_and_score(inputs)
    # score = round(0.62*0 + 0.22*bal + 0.16*100)
    expected_score = round(0.22 * expected_bal + 0.16 * 100)
    assert r.score == expected_score


def test_balance_default_when_no_dv():
    inputs = {"final_ah": 50, "rated_ah": 100, "root_cause": "__none__"}
    r = derive_and_score(inputs)
    assert r.dv_after_mv is None and r.dv_bms_mv is None and r.dv_before_mv is None
    # bal should be BAL_DEFAULT (70)
    expected = round(0.62 * 50 + 0.22 * BAL_DEFAULT + 0.16 * 100)
    assert r.score == expected


def test_soh_requires_rated_ah():
    r = derive_and_score({"measured_ah": 90, "final_ah": 95})  # no rated_ah
    assert r.soh_incoming is None
    assert r.soh_after is None
    assert r.soh_gain is None


def test_dv_needs_two_readings():
    r = derive_and_score({}, cells_before=[3.30], cells_after=[])
    assert r.dv_before_mv is None
    assert r.dv_after_mv is None


def test_out_of_warranty():
    r = derive_and_score({"age_months": 30, "orig_warranty_months": 24})
    assert r.warranty_status == "Out of warranty"


def test_negative_tat_is_ignored():
    r = derive_and_score(
        {
            "date_in": datetime(2026, 1, 2, 10, 0, 0),
            "date_out": datetime(2026, 1, 1, 10, 0, 0),  # before date_in
        }
    )
    assert r.tat_minutes is None


def test_bms_soh_fallback_for_score():
    # No measured/final Ah, but BMS reports SoH -> used as the soh component.
    r = derive_and_score({"bms_soh": 80, "root_cause": "__none__"})
    assert r.soh_incoming is None and r.soh_after is None
    expected = round(0.62 * 80 + 0.22 * BAL_DEFAULT + 0.16 * 100)
    assert r.score == expected


def test_resale_none_without_price():
    r = derive_and_score({"final_ah": 95, "rated_ah": 100, "root_cause": "Cell degradation"})
    assert r.resale_value is None


@pytest.mark.parametrize(
    "score_target,grade,mult",
    [(90, "A", 0.60), (75, "B", 0.45), (55, "C", 0.25), (20, "D", 0.05)],
)
def test_resale_multiplier_by_grade(score_target, grade, mult):
    # Drive score purely via soh so we can target a grade band.
    inputs = {
        "final_ah": score_target,
        "rated_ah": 100,
        "min_cell_v": 3.30,
        "max_cell_v": 3.31,  # bal 100
        "root_cause": "Cell degradation",  # fault 72
        "new_battery_price": 1000,
    }
    r = derive_and_score(inputs)
    assert r.grade == grade
    assert r.resale_value == round(1000 * mult)


def test_grade_thresholds():
    assert derive_and_score({"bms_soh": 100}).grade in {"A"}
    d = derive_and_score(
        {"final_ah": 0, "rated_ah": 100, "min_cell_v": 3.3, "max_cell_v": 3.6,
         "outcome": "Warranty rejected"}
    )
    # 0.62*0 + 0.22*15 + 0.16*10 = 3.3 + 1.6 = 4.9 -> 5 -> grade D
    assert d.grade == "D"
    assert d.underwriting_flag == "bad"
