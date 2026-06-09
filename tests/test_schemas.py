"""Schema-level guarantees: the derived block is response-only."""
from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.schemas.job import JobCreate, JobRead


def test_job_create_rejects_derived_block():
    with pytest.raises(ValidationError):
        JobCreate.model_validate({"derived": {"score": 99}})


def test_job_create_rejects_arbitrary_top_level_field():
    with pytest.raises(ValidationError):
        JobCreate.model_validate({"score": 99})


def test_job_read_exposes_derived_and_audit():
    job = JobRead.model_validate(
        {
            "id": 1,
            "jcno": "BTN-260101-001",
            "derived": {"score": 88, "grade": "A"},
            "audit": {"created_by": 1},
        }
    )
    assert job.derived.score == 88
    assert job.derived.grade == "A"
    assert job.audit.created_by == 1
    # derived defaults remain None where unset
    assert job.derived.resale_value is None


def test_nested_sections_default():
    job = JobCreate()
    assert job.customer.customer_name is None
    assert job.diagnostics.multimeter.rest_v is None
    assert job.parts == []
