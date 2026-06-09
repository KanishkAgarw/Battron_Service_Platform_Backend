"""Per-cell voltages, before/after grids (§5)."""
from __future__ import annotations

from decimal import Decimal

from sqlalchemy import BigInteger, Enum, ForeignKey, Numeric, SmallInteger
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base
from app.models.enums import CellPhase


class JobCellReading(Base):
    __tablename__ = "job_cell_readings"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    job_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("jobs.id"), nullable=False, index=True
    )
    phase: Mapped[CellPhase] = mapped_column(
        Enum(CellPhase, native_enum=True, values_callable=lambda e: [m.value for m in e]),
        nullable=False,
    )
    cell_index: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    voltage: Mapped[Decimal | None] = mapped_column(Numeric(6, 3), nullable=True)

    job: Mapped["Job"] = relationship("Job", back_populates="cell_readings")


from app.models.job import Job  # noqa: E402
