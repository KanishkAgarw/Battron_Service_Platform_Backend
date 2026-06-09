"""Score history — collateral health over time (§6, optional)."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, Integer, Numeric, SmallInteger, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class JobScoreHistory(Base):
    __tablename__ = "job_score_history"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    job_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("jobs.id"), nullable=False, index=True
    )
    score: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    grade: Mapped[str | None] = mapped_column(String(1), nullable=True)
    soh: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    dv_mv: Mapped[int | None] = mapped_column(Integer, nullable=True)
    resale_value: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    safety_flag: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    computed_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.current_timestamp()
    )

    job: Mapped["Job"] = relationship("Job", back_populates="score_history")


from app.models.job import Job  # noqa: E402
