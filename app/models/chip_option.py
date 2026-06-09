"""Controlled vocabulary for chips (complaint / visual / action)."""
from __future__ import annotations

from sqlalchemy import Boolean, Enum, SmallInteger, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.models.enums import ChipCategory


class ChipOption(Base):
    __tablename__ = "chip_options"

    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True, autoincrement=True)
    category: Mapped[ChipCategory] = mapped_column(
        Enum(ChipCategory, native_enum=True, values_callable=lambda e: [m.value for m in e]),
        nullable=False,
        index=True,
    )
    label: Mapped[str] = mapped_column(String(80), nullable=False)
    is_safety: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    sort_order: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
