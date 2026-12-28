from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class MedicalRecordCreate(BaseModel):
    appointment_id: UUID
    symptoms: str = Field(min_length=3, max_length=10000)
    clinical_notes: str | None = Field(default=None, max_length=10000)
    diagnosis: str | None = Field(default=None, max_length=5000)
    treatment_details: str | None = Field(default=None, max_length=10000)


class MedicalRecordUpdate(BaseModel):
    symptoms: str | None = Field(default=None, min_length=3, max_length=10000)
    clinical_notes: str | None = Field(default=None, max_length=10000)
    diagnosis: str | None = Field(default=None, max_length=5000)
    treatment_details: str | None = Field(default=None, max_length=10000)


class MedicalRecordResponse(BaseModel):
    id: UUID
    patient_id: UUID
    doctor_id: UUID
    appointment_id: UUID
    symptoms: str
    clinical_notes: str | None
    diagnosis: str | None = None
    treatment_details: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class PrescriptionItemCreate(BaseModel):
    medicine_name: str = Field(min_length=1, max_length=255)
    dosage: str = Field(min_length=1, max_length=255)
    frequency: str = Field(min_length=1, max_length=255)
    duration: str = Field(min_length=1, max_length=255)
    quantity: int = Field(gt=0, le=100000)
    additional_instructions: str | None = Field(default=None, max_length=2000)


class PrescriptionCreate(BaseModel):
    medical_record_id: UUID
    instructions: str | None = Field(default=None, max_length=5000)
    items: list[PrescriptionItemCreate] = Field(min_length=1, max_length=100)


class PrescriptionItemResponse(BaseModel):
    id: UUID
    medicine_name: str
    dosage: str
    frequency: str
    duration: str
    quantity: int
    additional_instructions: str | None

    model_config = {"from_attributes": True}


class PrescriptionResponse(BaseModel):
    id: UUID
    patient_id: UUID
    doctor_id: UUID
    medical_record_id: UUID
    instructions: str | None
    prescription_date: datetime
    items: list[PrescriptionItemResponse]

    model_config = {"from_attributes": True}
