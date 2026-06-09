"""Meta / reference data schemas."""
from __future__ import annotations

from pydantic import BaseModel


class MetaOptionsResponse(BaseModel):
    complaints: list[str]
    visual: list[str]
    visual_safety: list[str]
    actions: list[str]
    channel: list[str]
    financed: list[str]
    chemistry: list[str]
    reached_full: list[str]
    subsystem: list[str]
    root_cause: list[str]
    outcome: list[str]
