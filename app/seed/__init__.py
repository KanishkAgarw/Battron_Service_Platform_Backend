"""Seed scripts. Run everything with: python -m app.seed"""
from app.seed.bootstrap_admin import bootstrap_admin
from app.seed.chip_options import seed_chip_options

__all__ = ["seed_chip_options", "bootstrap_admin"]
