"""Shared enum definitions used by models and schemas."""
from __future__ import annotations

import enum


class UserRole(str, enum.Enum):
    technician = "technician"
    admin = "admin"


class JobStatus(str, enum.Enum):
    draft = "draft"
    in_progress = "in_progress"
    done = "done"


class ChipCategory(str, enum.Enum):
    complaint = "complaint"
    visual = "visual"
    action = "action"


class CellPhase(str, enum.Enum):
    before = "before"
    after = "after"
