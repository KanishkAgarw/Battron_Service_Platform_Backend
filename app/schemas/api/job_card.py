"""JobCard schemas — frontend JobData contract."""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class Part(BaseModel):
    b: str = ""
    s: str = ""
    q: str = ""
    p: str = ""


class JobFields(BaseModel):
    model_config = ConfigDict(extra="allow")

    jcno: str = ""
    datein: str = ""
    dateout: str = ""
    channel: str = ""
    tech: str = ""
    cust: str = ""
    mobile: str = ""
    vreg: str = ""
    vmodel: str = ""
    financed: str = "Unknown"
    lender: str = ""
    loanid: str = ""
    bbrand: str = ""
    chem: str = ""
    volt: str = ""
    ah: str = ""
    config: str = ""
    cellqty: str = ""
    bms: str = ""
    serial: str = ""
    invdate: str = ""
    age: str = ""
    origwarr: str = ""
    warrstatus: str = ""
    repkm: str = ""
    complaintNotes: str = ""
    restv: str = ""
    loadv: str = ""
    sag: str = ""
    chgv: str = ""
    soc: str = ""
    bmssoh: str = ""
    cyclesbms: str = ""
    mincellv: str = ""
    maxcellv: str = ""
    dvbms: str = ""
    maxtemp: str = ""
    faultcodes: str = ""
    chgcur: str = ""
    chgtime: str = ""
    reachedfull: str = "—"
    dischcur: str = ""
    measah: str = ""
    soh: str = ""
    dischtime: str = ""
    cutoff: str = ""
    dvbefore: str = ""
    dvafter: str = ""
    baltime: str = ""
    subsystem: str = "—"
    rootcause: str = "—"
    sohbefore: str = ""
    sohafter: str = ""
    sohgain: str = ""
    fault: str = ""
    tat: str = ""
    finah: str = ""
    finrange: str = ""
    newprice: str = ""
    charges: str = ""
    warrgiven: str = ""
    outcome: str = "—"
    verdict: str = ""


class JobCard(BaseModel):
    fields: JobFields = Field(default_factory=JobFields)
    complaints: list[str] = Field(default_factory=list)
    visual: list[str] = Field(default_factory=list)
    actions: list[str] = Field(default_factory=list)
    parts: list[Part] = Field(default_factory=list)
    cb: list[str] = Field(default_factory=list)
    ca: list[str] = Field(default_factory=list)


class JobCardComputed(BaseModel):
    job: JobCard
    status: str  # "Draft" | "Done"
    done: bool


class CreateJobRequest(BaseModel):
    fields: JobFields = Field(default_factory=JobFields)


class CreateJobResponse(BaseModel):
    job: JobCard
    status: str = "Draft"
    done: bool = False


class SaveJobResponse(BaseModel):
    job: JobCardComputed
    total_saved: int | None = None
