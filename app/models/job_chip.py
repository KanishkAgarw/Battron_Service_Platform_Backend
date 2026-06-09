"""Association of chip selections to a job."""
from __future__ import annotations

from sqlalchemy import ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class JobChip(Base):
    __tablename__ = "job_chips"

    # NB: matches battron_ddl.sql exactly (id is a plain INT PK, not auto-increment).
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)
    job_id: Mapped[int] = mapped_column(Integer, ForeignKey("jobs.id"), nullable=False, index=True)
    chip_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("chip_options.id"), nullable=False, index=True
    )

    job: Mapped["Job"] = relationship("Job", back_populates="chips")
    chip: Mapped["ChipOption"] = relationship("ChipOption")


from app.models.job import Job  # noqa: E402
from app.models.chip_option import ChipOption  # noqa: E402
