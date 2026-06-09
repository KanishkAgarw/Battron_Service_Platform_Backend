"""Run all seeds: ``python -m app.seed``"""
from __future__ import annotations

from app.core.db import SessionLocal
from app.seed.bootstrap_admin import bootstrap_admin
from app.seed.chip_options import seed_chip_options


def main() -> None:
    db = SessionLocal()
    try:
        chip_result = seed_chip_options(db)
        print(
            f"chip_options seeded: {chip_result['created']} created, "
            f"{chip_result['updated']} updated."
        )
        print(bootstrap_admin(db))
    finally:
        db.close()


if __name__ == "__main__":
    main()
