"""Job model — one row per job card."""
from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    DateTime,
    Enum,
    Integer,
    Numeric,
    SmallInteger,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base
from app.models.enums import JobStatus


class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    jcno: Mapped[str] = mapped_column(String(24), nullable=False, index=True)
    status: Mapped[JobStatus] = mapped_column(
        Enum(JobStatus, native_enum=True, values_callable=lambda e: [m.value for m in e]),
        nullable=False,
        default=JobStatus.draft,
    )
    technician_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True, index=True)

    # §1 job & customer
    channel: Mapped[str | None] = mapped_column(String(40), nullable=True)
    customer_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    mobile: Mapped[str | None] = mapped_column(String(20), nullable=True)
    vehicle_reg: Mapped[str | None] = mapped_column(String(20), nullable=True)
    vehicle_model: Mapped[str | None] = mapped_column(String(80), nullable=True)
    date_in: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # §2 financing
    financed: Mapped[str | None] = mapped_column(String(10), nullable=True)
    lender: Mapped[str | None] = mapped_column(String(80), nullable=True)
    loan_id: Mapped[str | None] = mapped_column(String(60), nullable=True)

    # §3 battery identification
    brand: Mapped[str | None] = mapped_column(String(80), nullable=True)
    chemistry: Mapped[str | None] = mapped_column(String(20), nullable=True)
    pack_voltage: Mapped[Decimal | None] = mapped_column(Numeric(7, 2), nullable=True)
    rated_ah: Mapped[Decimal | None] = mapped_column(Numeric(7, 2), nullable=True)
    config: Mapped[str | None] = mapped_column(String(20), nullable=True)
    cell_qty: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    bms: Mapped[str | None] = mapped_column(String(80), nullable=True)
    serial: Mapped[str | None] = mapped_column(String(80), nullable=True)
    invoice_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    age_months: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    orig_warranty_months: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)

    # §4 complaint
    reported_backup: Mapped[str | None] = mapped_column(String(40), nullable=True)
    complaint_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # §5 diagnostics: multimeter
    rest_v: Mapped[Decimal | None] = mapped_column(Numeric(7, 2), nullable=True)
    load_v: Mapped[Decimal | None] = mapped_column(Numeric(7, 2), nullable=True)
    charger_v: Mapped[Decimal | None] = mapped_column(Numeric(7, 2), nullable=True)
    # BMS read
    soc: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    bms_soh: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    cycle_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    min_cell_v: Mapped[Decimal | None] = mapped_column(Numeric(6, 3), nullable=True)
    max_cell_v: Mapped[Decimal | None] = mapped_column(Numeric(6, 3), nullable=True)
    max_temp: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    fault_codes: Mapped[str | None] = mapped_column(String(255), nullable=True)
    # charger
    charge_current: Mapped[Decimal | None] = mapped_column(Numeric(7, 2), nullable=True)
    charge_time: Mapped[str | None] = mapped_column(String(10), nullable=True)
    reached_full: Mapped[str | None] = mapped_column(String(5), nullable=True)
    # discharger (capacity test -> SoH)
    discharge_current: Mapped[Decimal | None] = mapped_column(Numeric(7, 2), nullable=True)
    measured_ah: Mapped[Decimal | None] = mapped_column(Numeric(7, 2), nullable=True)
    discharge_time: Mapped[str | None] = mapped_column(String(10), nullable=True)
    cutoff_v: Mapped[Decimal | None] = mapped_column(Numeric(7, 2), nullable=True)
    # balancer
    balance_time: Mapped[str | None] = mapped_column(String(10), nullable=True)

    # §6 diagnosis & work
    subsystem: Mapped[str | None] = mapped_column(String(40), nullable=True)
    root_cause: Mapped[str | None] = mapped_column(String(40), nullable=True)
    diagnosis_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # §8 result & handover
    date_out: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    final_ah: Mapped[Decimal | None] = mapped_column(Numeric(7, 2), nullable=True)
    new_battery_price: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    charges: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    warranty_given_months: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    outcome: Mapped[str | None] = mapped_column(String(40), nullable=True)
    verdict: Mapped[str | None] = mapped_column(Text, nullable=True)

    # derived / computed (written by backend on every save)
    sag_v: Mapped[Decimal | None] = mapped_column(Numeric(7, 2), nullable=True)
    dv_bms_mv: Mapped[int | None] = mapped_column(Integer, nullable=True)
    dv_before_mv: Mapped[int | None] = mapped_column(Integer, nullable=True)
    dv_after_mv: Mapped[int | None] = mapped_column(Integer, nullable=True)
    soh_incoming: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    soh_after: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    soh_gain: Mapped[Decimal | None] = mapped_column(Numeric(6, 2), nullable=True)
    warranty_status: Mapped[str | None] = mapped_column(String(60), nullable=True)
    tat_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    est_range_km: Mapped[int | None] = mapped_column(Integer, nullable=True)
    safety_flag: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    score: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    grade: Mapped[str | None] = mapped_column(String(1), nullable=True)
    resale_value: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    resale_fit: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    underwriting_flag: Mapped[str | None] = mapped_column(String(60), nullable=True)

    # audit
    created_by: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    updated_by: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.current_timestamp()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp(),
    )

    # relationships (ORM convenience; cascades handled in app logic / DB)
    parts: Mapped[list["JobPart"]] = relationship(
        "JobPart", back_populates="job", cascade="all, delete-orphan", lazy="selectin"
    )
    cell_readings: Mapped[list["JobCellReading"]] = relationship(
        "JobCellReading", back_populates="job", cascade="all, delete-orphan", lazy="selectin"
    )
    chips: Mapped[list["JobChip"]] = relationship(
        "JobChip", back_populates="job", cascade="all, delete-orphan", lazy="selectin"
    )
    score_history: Mapped[list["JobScoreHistory"]] = relationship(
        "JobScoreHistory", back_populates="job", cascade="all, delete-orphan", lazy="selectin"
    )


from app.models.job_part import JobPart  # noqa: E402
from app.models.job_cell_reading import JobCellReading  # noqa: E402
from app.models.job_chip import JobChip  # noqa: E402
from app.models.job_score_history import JobScoreHistory  # noqa: E402
