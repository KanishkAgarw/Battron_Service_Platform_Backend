"""Map between normalized ``Job`` rows and frontend ``JobCard`` objects."""
from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.chip_option import ChipOption
from app.models.enums import CellPhase, ChipCategory, JobStatus
from app.models.job import Job
from app.models.job_cell_reading import JobCellReading
from app.models.job_chip import JobChip
from app.models.job_part import JobPart
from app.models.user import User
from app.schemas.api.job_card import JobCard, JobFields, Part
from app.services.job_calc import (
    _format_km,
    _format_mv,
    _format_pct,
    _format_sag,
    _format_soh_gain,
    _format_tat,
    _num,
    _parse_dt,
    recalc_job_card,
)
from app.services.scoring import DerivedResult


def _maybe_decimal(value: str) -> Decimal | None:
    n = _num(value)
    return Decimal(str(n)) if n is not None else None


def _maybe_int(value: str) -> int | None:
    n = _num(value)
    return int(n) if n is not None else None


def _str_decimal(value: Decimal | float | int | None) -> str:
    if value is None:
        return ""
    return str(value).rstrip("0").rstrip(".") if "." in str(value) else str(value)


def _fmt_datetime(value: datetime | None) -> str:
    if value is None:
        return ""
    return value.strftime("%Y-%m-%dT%H:%M")


def _fmt_date(value: date | None) -> str:
    if value is None:
        return ""
    return value.isoformat()


def _dash_field(value: str | None) -> str:
    return value if value else "—"


def job_to_card(job: Job, technician_name: str = "") -> JobCard:
    """Build a ``JobCard`` from a loaded ``Job`` row + child relations."""
    tech = technician_name or ""
    fields = JobFields(
        jcno=job.jcno,
        datein=_fmt_datetime(job.date_in),
        dateout=_fmt_datetime(job.date_out),
        channel=job.channel or "",
        tech=tech,
        cust=job.customer_name or "",
        mobile=job.mobile or "",
        vreg=job.vehicle_reg or "",
        vmodel=job.vehicle_model or "",
        financed=job.financed or "Unknown",
        lender=job.lender or "",
        loanid=job.loan_id or "",
        bbrand=job.brand or "",
        chem=job.chemistry or "",
        volt=_str_decimal(job.pack_voltage),
        ah=_str_decimal(job.rated_ah),
        config=job.config or "",
        cellqty=str(job.cell_qty) if job.cell_qty is not None else "",
        bms=job.bms or "",
        serial=job.serial or "",
        invdate=_fmt_date(job.invoice_date),
        age=str(job.age_months) if job.age_months is not None else "",
        origwarr=str(job.orig_warranty_months) if job.orig_warranty_months is not None else "",
        warrstatus=job.warranty_status or "",
        repkm=job.reported_backup or "",
        complaintNotes=job.complaint_notes or "",
        restv=_str_decimal(job.rest_v),
        loadv=_str_decimal(job.load_v),
        sag=_format_sag(float(job.sag_v) if job.sag_v is not None else None),
        chgv=_str_decimal(job.charger_v),
        soc=_str_decimal(job.soc),
        bmssoh=_str_decimal(job.bms_soh),
        cyclesbms=str(job.cycle_count) if job.cycle_count is not None else "",
        mincellv=_str_decimal(job.min_cell_v),
        maxcellv=_str_decimal(job.max_cell_v),
        dvbms=_format_mv(job.dv_bms_mv),
        maxtemp=_str_decimal(job.max_temp),
        faultcodes=job.fault_codes or "",
        chgcur=_str_decimal(job.charge_current),
        chgtime=job.charge_time or "",
        reachedfull=job.reached_full or "—",
        dischcur=_str_decimal(job.discharge_current),
        measah=_str_decimal(job.measured_ah),
        soh=_format_pct(float(job.soh_incoming) if job.soh_incoming is not None else None),
        dischtime=job.discharge_time or "",
        cutoff=_str_decimal(job.cutoff_v),
        dvbefore=_format_mv(job.dv_before_mv),
        dvafter=_format_mv(job.dv_after_mv),
        baltime=job.balance_time or "",
        subsystem=_dash_field(job.subsystem),
        rootcause=_dash_field(job.root_cause),
        sohbefore=_format_pct(float(job.soh_incoming) if job.soh_incoming is not None else None),
        sohafter=_format_pct(float(job.soh_after) if job.soh_after is not None else None),
        sohgain=_format_soh_gain(float(job.soh_gain) if job.soh_gain is not None else None),
        fault=job.diagnosis_notes or "",
        tat=_format_tat(job.tat_minutes),
        finah=_str_decimal(job.final_ah),
        finrange=_format_km(job.est_range_km),
        newprice=_str_decimal(job.new_battery_price),
        charges=_str_decimal(job.charges),
        warrgiven=str(job.warranty_given_months) if job.warranty_given_months is not None else "",
        outcome=_dash_field(job.outcome),
        verdict=job.verdict or "",
    )

    complaints: list[str] = []
    visual: list[str] = []
    actions: list[str] = []
    for link in job.chips:
        chip = link.chip
        if chip is None:
            continue
        if chip.category == ChipCategory.complaint:
            complaints.append(chip.label)
        elif chip.category == ChipCategory.visual:
            visual.append(chip.label)
        elif chip.category == ChipCategory.action:
            actions.append(chip.label)

    parts = [
        Part(
            b=p.brand or "",
            s=p.spec or "",
            q=str(p.qty).rstrip("0").rstrip(".") if p.qty is not None else "",
            p=p.position or "",
        )
        for p in sorted(job.parts, key=lambda x: x.sort_order)
    ]

    before = sorted(
        (r for r in job.cell_readings if r.phase == CellPhase.before),
        key=lambda r: r.cell_index,
    )
    after = sorted(
        (r for r in job.cell_readings if r.phase == CellPhase.after),
        key=lambda r: r.cell_index,
    )
    cb = [_str_decimal(r.voltage) for r in before if r.voltage is not None]
    ca = [_str_decimal(r.voltage) for r in after if r.voltage is not None]

    return JobCard(
        fields=fields,
        complaints=complaints,
        visual=visual,
        actions=actions,
        parts=parts,
        cb=cb,
        ca=ca,
    )


def load_job(db: Session, jcno: str) -> Job | None:
    return db.execute(
        select(Job)
        .where(Job.jcno == jcno)
        .options(
            selectinload(Job.parts),
            selectinload(Job.cell_readings),
            selectinload(Job.chips).selectinload(JobChip.chip),
        )
    ).scalar_one_or_none()


def technician_name(db: Session, job: Job) -> str:
    if job.technician_id is None:
        return ""
    user = db.get(User, job.technician_id)
    return user.full_name if user else ""


def apply_card_to_job(
    db: Session,
    job: Job,
    card: JobCard,
    user: User,
    db_status: JobStatus,
    derived: DerivedResult,
) -> None:
    """Write ``JobCard`` scalar + derived fields onto a ``Job`` row."""
    f = card.fields
    job.jcno = f.jcno or job.jcno
    job.status = db_status
    job.technician_id = user.id
    job.channel = f.channel or None
    job.customer_name = f.cust or None
    job.mobile = f.mobile or None
    job.vehicle_reg = f.vreg or None
    job.vehicle_model = f.vmodel or None
    job.date_in = _parse_dt(f.datein)
    job.date_out = _parse_dt(f.dateout)
    job.financed = f.financed or None
    job.lender = f.lender or None
    job.loan_id = f.loanid or None
    job.brand = f.bbrand or None
    job.chemistry = f.chem or None
    job.pack_voltage = _maybe_decimal(f.volt)
    job.rated_ah = _maybe_decimal(f.ah)
    job.config = f.config or None
    job.cell_qty = _maybe_int(f.cellqty)
    job.bms = f.bms or None
    job.serial = f.serial or None
    if f.invdate:
        try:
            job.invoice_date = date.fromisoformat(f.invdate)
        except ValueError:
            job.invoice_date = None
    else:
        job.invoice_date = None
    job.age_months = _maybe_int(f.age)
    job.orig_warranty_months = _maybe_int(f.origwarr)
    job.reported_backup = f.repkm or None
    job.complaint_notes = f.complaintNotes or None
    job.rest_v = _maybe_decimal(f.restv)
    job.load_v = _maybe_decimal(f.loadv)
    job.charger_v = _maybe_decimal(f.chgv)
    job.soc = _maybe_decimal(f.soc)
    job.bms_soh = _maybe_decimal(f.bmssoh)
    job.cycle_count = _maybe_int(f.cyclesbms)
    job.min_cell_v = _maybe_decimal(f.mincellv)
    job.max_cell_v = _maybe_decimal(f.maxcellv)
    job.max_temp = _maybe_decimal(f.maxtemp)
    job.fault_codes = f.faultcodes or None
    job.charge_current = _maybe_decimal(f.chgcur)
    job.charge_time = f.chgtime or None
    job.reached_full = None if f.reachedfull == "—" else f.reachedfull or None
    job.discharge_current = _maybe_decimal(f.dischcur)
    job.measured_ah = _maybe_decimal(f.measah)
    job.discharge_time = f.dischtime or None
    job.cutoff_v = _maybe_decimal(f.cutoff)
    job.balance_time = f.baltime or None
    job.subsystem = None if f.subsystem == "—" else f.subsystem or None
    job.root_cause = None if f.rootcause == "—" else f.rootcause or None
    job.diagnosis_notes = f.fault or None
    job.final_ah = _maybe_decimal(f.finah)
    job.new_battery_price = _maybe_decimal(f.newprice)
    job.charges = _maybe_decimal(f.charges)
    job.warranty_given_months = _maybe_int(f.warrgiven)
    job.outcome = None if f.outcome == "—" else f.outcome or None
    job.verdict = f.verdict or None
    job.sag_v = derived.sag_v
    job.dv_bms_mv = derived.dv_bms_mv
    job.dv_before_mv = derived.dv_before_mv
    job.dv_after_mv = derived.dv_after_mv
    job.soh_incoming = derived.soh_incoming
    job.soh_after = derived.soh_after
    job.soh_gain = derived.soh_gain
    job.warranty_status = derived.warranty_status
    job.tat_minutes = derived.tat_minutes
    job.est_range_km = derived.est_range_km
    job.safety_flag = derived.safety_flag
    job.score = derived.score
    job.grade = derived.grade
    job.resale_value = derived.resale_value
    job.resale_fit = derived.resale_fit
    job.underwriting_flag = derived.underwriting_flag
    if job.created_by is None:
        job.created_by = user.id
    job.updated_by = user.id


def _next_job_chip_id(db: Session) -> int:
    current = db.scalar(select(func.max(JobChip.id)))
    return int(current or 0) + 1


def sync_parts(job: Job, card: JobCard) -> None:
    job.parts.clear()
    for i, part in enumerate(card.parts):
        job.parts.append(
            JobPart(
                brand=part.b or None,
                spec=part.s or None,
                qty=_maybe_decimal(part.q),
                position=part.p or None,
                sort_order=i,
            )
        )


def sync_cells(job: Job, card: JobCard) -> None:
    job.cell_readings.clear()
    for i, voltage in enumerate(card.cb, start=1):
        v = _maybe_decimal(voltage)
        if v is not None:
            job.cell_readings.append(
                JobCellReading(phase=CellPhase.before, cell_index=i, voltage=v)
            )
    for i, voltage in enumerate(card.ca, start=1):
        v = _maybe_decimal(voltage)
        if v is not None:
            job.cell_readings.append(
                JobCellReading(phase=CellPhase.after, cell_index=i, voltage=v)
            )


def sync_chips(db: Session, job: Job, card: JobCard) -> None:
    job.chips.clear()
    chip_id = _next_job_chip_id(db)
    mappings: list[tuple[ChipCategory, list[str]]] = [
        (ChipCategory.complaint, card.complaints),
        (ChipCategory.visual, card.visual),
        (ChipCategory.action, card.actions),
    ]
    for category, labels in mappings:
        for label in labels:
            if not label:
                continue
            chip = db.execute(
                select(ChipOption).where(
                    ChipOption.category == category,
                    ChipOption.label == label,
                )
            ).scalar_one_or_none()
            if chip is None:
                continue
            job.chips.append(JobChip(id=chip_id, job_id=int(job.id), chip_id=chip.id))
            chip_id += 1


def persist_card(
    db: Session,
    job: Job,
    card: JobCard,
    user: User,
    db_status: JobStatus,
) -> tuple[JobCard, str, bool, DerivedResult]:
    """Recalculate, apply to ORM row, sync child tables."""
    card, frontend_status, done, derived = recalc_job_card(card)
    apply_card_to_job(db, job, card, user, db_status, derived)
    sync_parts(job, card)
    sync_cells(job, card)
    sync_chips(db, job, card)
    return card, frontend_status, done, derived


def frontend_status_to_db(frontend_status: str) -> JobStatus:
    if frontend_status == "Done":
        return JobStatus.done
    return JobStatus.in_progress
