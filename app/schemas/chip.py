"""Chip option schemas."""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from app.models.enums import ChipCategory


class ChipOptionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    category: ChipCategory
    label: str
    is_safety: bool
    sort_order: int
    is_active: bool
