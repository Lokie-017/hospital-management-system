from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.bed import AdmissionStatus, BedStatus


class BedCreate(BaseModel):
    bed_number: str = Field(min_length=1, max_length=32)
    ward: str = Field(min_length=1, max_length=255)
    bed_type: str = Field(min_length=1, max_length=255)
    department_id: UUID | None = None
    status: BedStatus = BedStatus.AVAILABLE


class BedUpdate(BaseModel):
    bed_number: str | None = Field(default=None, min_length=1, max_length=32)
    ward: str | None = Field(default=None, min_length=1, max_length=255)
    bed_type: str | None = Field(default=None, min_length=1, max_length=255)
    department_id: UUID | None = None
    status: BedStatus | None = None


class BedResponse(BaseModel):
    id: UUID
    bed_number: str
    ward: str
    bed_type: str
    department_id: UUID | None
    status: BedStatus

    model_config = {"from_attributes": True}


class AdmissionCreate(BaseModel):
    patient_id: UUID
    bed_id: UUID
    reason: str = Field(min_length=3, max_length=5000)


class AdmissionResponse(BaseModel):
    id: UUID
    patient_id: UUID
    bed_id: UUID
    admitted_at: datetime
    discharged_at: datetime | None
    reason: str
    discharge_notes: str | None
    status: AdmissionStatus

    model_config = {"from_attributes": True}


class DischargeRequest(BaseModel):
    discharge_notes: str | None = Field(default=None, max_length=5000)
