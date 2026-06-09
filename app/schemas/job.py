"""Nested Job schemas grouped by section.

The ``derived`` block is response-only: it is never accepted on input. Input
models (``JobCreate`` / ``JobUpdate``) simply do not declare it, so any
``derived`` key sent by a client is ignored (and rejected outright when a model
is configured with ``extra="forbid"``).
"""
from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import JobStatus


# ---------------------------------------------------------------------------
# Input sections
# ---------------------------------------------------------------------------
class CustomerSection(BaseModel):
    channel: str | None = None
    customer_name: str | None = None
    mobile: str | None = None
    vehicle_reg: str | None = None
    vehicle_model: str | None = None


class FinancingSection(BaseModel):
    financed: str | None = None  # Unknown / Yes / No
    lender: str | None = None
    loan_id: str | None = None


class BatterySection(BaseModel):
    brand: str | None = None
    chemistry: str | None = None  # LFP / NMC / Lead-acid
    pack_voltage: float | None = None
    rated_ah: float | None = None
    config: str | None = None
    cell_qty: int | None = None
    bms: str | None = None
    serial: str | None = None
    invoice_date: date | None = None
    age_months: int | None = None
    orig_warranty_months: int | None = None


class ComplaintSection(BaseModel):
    reported_backup: str | None = None
    complaint_notes: str | None = None
    chip_ids: list[int] = Field(default_factory=list)  # complaint-category chips


# --- diagnostics sub-sections ---------------------------------------------
class MultimeterReadings(BaseModel):
    rest_v: float | None = None
    load_v: float | None = None
    charger_v: float | None = None


class BmsReadings(BaseModel):
    soc: float | None = None
    bms_soh: float | None = None
    cycle_count: int | None = None
    min_cell_v: float | None = None
    max_cell_v: float | None = None
    max_temp: float | None = None
    fault_codes: str | None = None


class ChargerReadings(BaseModel):
    charge_current: float | None = None
    charge_time: str | None = None  # hh:mm
    reached_full: str | None = None  # Yes / No


class DischargerReadings(BaseModel):
    discharge_current: float | None = None
    measured_ah: float | None = None
    discharge_time: str | None = None  # hh:mm
    cutoff_v: float | None = None


class BalancerReadings(BaseModel):
    balance_time: str | None = None  # hh:mm


class CellGrids(BaseModel):
    """Per-cell voltages, before/after."""

    before: list[float] = Field(default_factory=list)
    after: list[float] = Field(default_factory=list)


class DiagnosticsSection(BaseModel):
    multimeter: MultimeterReadings = Field(default_factory=MultimeterReadings)
    bms: BmsReadings = Field(default_factory=BmsReadings)
    charger: ChargerReadings = Field(default_factory=ChargerReadings)
    discharger: DischargerReadings = Field(default_factory=DischargerReadings)
    balancer: BalancerReadings = Field(default_factory=BalancerReadings)
    cells: CellGrids = Field(default_factory=CellGrids)
    visual_chip_ids: list[int] = Field(default_factory=list)  # visual-category chips


class DiagnosisSection(BaseModel):
    subsystem: str | None = None
    root_cause: str | None = None
    diagnosis_notes: str | None = None
    action_chip_ids: list[int] = Field(default_factory=list)  # action-category chips


class PartInput(BaseModel):
    brand: str | None = None
    spec: str | None = None
    qty: float | None = None
    position: str | None = None
    sort_order: int = 0


class ResultSection(BaseModel):
    final_ah: float | None = None
    new_battery_price: float | None = None
    charges: float | None = None
    warranty_given_months: int | None = None
    outcome: str | None = None
    verdict: str | None = None


# ---------------------------------------------------------------------------
# Response-only blocks
# ---------------------------------------------------------------------------
class DerivedBlock(BaseModel):
    """All backend-computed fields. RESPONSE ONLY — never accepted on input."""

    model_config = ConfigDict(from_attributes=True)

    sag_v: float | None = None
    dv_bms_mv: int | None = None
    dv_before_mv: int | None = None
    dv_after_mv: int | None = None
    soh_incoming: float | None = None
    soh_after: float | None = None
    soh_gain: float | None = None
    warranty_status: str | None = None
    tat_minutes: int | None = None
    est_range_km: int | None = None
    safety_flag: bool = False
    score: int | None = None
    grade: str | None = None
    resale_value: float | None = None
    resale_fit: bool | None = None
    underwriting_flag: str | None = None


class AuditBlock(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    created_by: int | None = None
    updated_by: int | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


# ---------------------------------------------------------------------------
# Aggregate job models
# ---------------------------------------------------------------------------
class JobBase(BaseModel):
    """Shared input shape. Note: NO ``derived`` / ``audit`` here (response only)."""

    model_config = ConfigDict(extra="forbid")

    status: JobStatus = JobStatus.draft
    date_in: datetime | None = None
    date_out: datetime | None = None
    technician_id: int | None = None

    customer: CustomerSection = Field(default_factory=CustomerSection)
    financing: FinancingSection = Field(default_factory=FinancingSection)
    battery: BatterySection = Field(default_factory=BatterySection)
    complaint: ComplaintSection = Field(default_factory=ComplaintSection)
    diagnostics: DiagnosticsSection = Field(default_factory=DiagnosticsSection)
    diagnosis: DiagnosisSection = Field(default_factory=DiagnosisSection)
    parts: list[PartInput] = Field(default_factory=list)
    result: ResultSection = Field(default_factory=ResultSection)


class JobCreate(JobBase):
    """Create payload (job CRUD endpoints come later)."""


class JobUpdate(JobBase):
    """Update payload (job CRUD endpoints come later)."""


class JobRead(JobBase):
    """Full job representation including the read-only derived + audit blocks."""

    model_config = ConfigDict(extra="ignore")

    id: int
    jcno: str
    derived: DerivedBlock = Field(default_factory=DerivedBlock)
    audit: AuditBlock = Field(default_factory=AuditBlock)
