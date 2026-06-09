"""Tests for JobCard recalculation (calc.ts parity)."""
from __future__ import annotations

from app.schemas.api.job_card import JobCard, JobFields
from app.services.job_calc import recalc_job_card


def test_recalc_readonly_fields_and_done_status():
    card = JobCard(
        fields=JobFields(
            restv="60",
            loadv="58",
            ah="100",
            measah="90",
            finah="95",
            mincellv="3.30",
            maxcellv="3.31",
            datein="2026-05-31T14:30",
            dateout="2026-05-31T18:00",
            age="6",
            origwarr="24",
        ),
        cb=["3.20", "3.28"],
        ca=["3.30", "3.31"],
    )
    updated, status, done, derived = recalc_job_card(card)
    assert updated.fields.sag == "2.00 V"
    assert updated.fields.dvbms == "10"
    assert updated.fields.dvbefore == "80"
    assert updated.fields.dvafter == "10"
    assert updated.fields.soh == "90"
    assert updated.fields.sohafter == "95"
    assert updated.fields.sohgain == "+5 %"
    assert updated.fields.warrstatus == "In warranty (18 mo left)"
    assert updated.fields.tat == "3h 30m"
    assert status == "Done"
    assert done is True
    assert derived.score is not None
