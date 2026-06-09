"""Parts / cells used on a job (§7)."""
from __future__ import annotations

from decimal import Decimal

from sqlalchemy import BigInteger, ForeignKey, Numeric, SmallInteger, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class JobPart(Base):
    __tablename__ = "job_parts"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    job_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("jobs.id"), nullable=False, index=True
    )
    brand: Mapped[str | None] = mapped_column(String(120), nullable=True)
    spec: Mapped[str | None] = mapped_column(String(120), nullable=True)
    qty: Mapped[Decimal | None] = mapped_column(Numeric(8, 2), nullable=True)
    position: Mapped[str | None] = mapped_column(String(120), nullable=True)
    sort_order: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)

    job: Mapped["Job"] = relationship("Job", back_populates="parts")


from app.models.job import Job  # noqa: E402
