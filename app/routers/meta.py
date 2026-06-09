"""Reference / meta options for the frontend."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.models.chip_option import ChipOption
from app.models.enums import ChipCategory
from app.schemas.api.meta import MetaOptionsResponse
from app.services.meta_constants import (
    CHANNEL_OPTIONS,
    CHEMISTRY_OPTIONS,
    FINANCED_OPTIONS,
    OUTCOME_OPTIONS,
    REACHED_FULL_OPTIONS,
    ROOT_CAUSE_OPTIONS,
    SUBSYSTEM_OPTIONS,
    VIS_SAFETY_LABELS,
)

router = APIRouter(prefix="/meta", tags=["meta"])


@router.get("/options", response_model=MetaOptionsResponse)
def get_options(db: Session = Depends(get_db)) -> MetaOptionsResponse:
    chips = db.scalars(
        select(ChipOption)
        .where(ChipOption.is_active.is_(True))
        .order_by(ChipOption.category, ChipOption.sort_order)
    ).all()

    complaints = [c.label for c in chips if c.category == ChipCategory.complaint]
    visual = [c.label for c in chips if c.category == ChipCategory.visual]
    actions = [c.label for c in chips if c.category == ChipCategory.action]
    visual_safety = [label for label in visual if label in VIS_SAFETY_LABELS]

    return MetaOptionsResponse(
        complaints=complaints,
        visual=visual,
        visual_safety=visual_safety,
        actions=actions,
        channel=CHANNEL_OPTIONS,
        financed=FINANCED_OPTIONS,
        chemistry=CHEMISTRY_OPTIONS,
        reached_full=REACHED_FULL_OPTIONS,
        subsystem=SUBSYSTEM_OPTIONS,
        root_cause=ROOT_CAUSE_OPTIONS,
        outcome=OUTCOME_OPTIONS,
    )
