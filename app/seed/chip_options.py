"""Idempotent seed for the chip vocabulary (``chip_options``).

Re-running is safe: rows are matched on UNIQUE(category, label) and only
inserted when missing. Existing rows have ``is_safety`` / ``sort_order`` /
``is_active`` refreshed to the canonical values below.

Run with:  python -m app.seed.chip_options
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import SessionLocal
from app.models.chip_option import ChipOption
from app.models.enums import ChipCategory

# (label, is_safety) — order defines sort_order within each category.
COMPLAINT_CHIPS: list[str] = [
    "Reduced range / runs less",
    "Slow charging",
    "Not charging at all",
    "Not working / no power",
    "Overheating",
    "Water / rain damage",
    "Cuts off while driving",
    "Physical damage / accident",
]

VISUAL_CHIPS: list[tuple[str, bool]] = [
    ("Swelling / bulging", True),
    ("Leakage / electrolyte", True),
    ("Burnt / melted connector", True),
    ("Water ingress marks", True),
    ("Casing cracked", False),
    ("Loose connections", False),
    ("Looks OK", False),
]

ACTION_CHIPS: list[str] = [
    "Rebalancing",
    "Cell replacement",
    "Cell sorting / regroup",
    "BMS reset / reprogram",
    "BMS replacement",
    "Nickel strip re-weld",
    "Connector repair",
    "Wiring / fuse repair",
    "Casing / mechanical",
    "Sealing / waterproof",
    "Full recondition cycle",
    "Diagnosis only",
]


def _desired_rows() -> list[dict]:
    rows: list[dict] = []
    for i, label in enumerate(COMPLAINT_CHIPS):
        rows.append(
            {
                "category": ChipCategory.complaint,
                "label": label,
                "is_safety": False,
                "sort_order": i,
            }
        )
    for i, (label, is_safety) in enumerate(VISUAL_CHIPS):
        rows.append(
            {
                "category": ChipCategory.visual,
                "label": label,
                "is_safety": is_safety,
                "sort_order": i,
            }
        )
    for i, label in enumerate(ACTION_CHIPS):
        rows.append(
            {
                "category": ChipCategory.action,
                "label": label,
                "is_safety": False,
                "sort_order": i,
            }
        )
    return rows


def seed_chip_options(db: Session) -> dict[str, int]:
    """Insert missing chips / refresh existing ones. Returns counts."""
    created = 0
    updated = 0
    for row in _desired_rows():
        existing = db.execute(
            select(ChipOption).where(
                ChipOption.category == row["category"],
                ChipOption.label == row["label"],
            )
        ).scalar_one_or_none()

        if existing is None:
            db.add(
                ChipOption(
                    category=row["category"],
                    label=row["label"],
                    is_safety=row["is_safety"],
                    sort_order=row["sort_order"],
                    is_active=True,
                )
            )
            created += 1
        else:
            changed = (
                existing.is_safety != row["is_safety"]
                or existing.sort_order != row["sort_order"]
                or not existing.is_active
            )
            if changed:
                existing.is_safety = row["is_safety"]
                existing.sort_order = row["sort_order"]
                existing.is_active = True
                updated += 1

    db.commit()
    return {"created": created, "updated": updated}


def main() -> None:
    db = SessionLocal()
    try:
        result = seed_chip_options(db)
        print(
            f"chip_options seeded: {result['created']} created, "
            f"{result['updated']} updated."
        )
    finally:
        db.close()


if __name__ == "__main__":
    main()
