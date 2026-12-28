from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.emergency import EmergencyStatus


class HospitalCreate(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    address: str = Field(min_length=3, max_length=2000)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    phone: str | None = Field(default=None, max_length=32)
    email: str | None = Field(default=None, max_length=255)
    services: list[str] = Field(default_factory=list, max_length=100)
    is_active: bool = True


class EmergencyRequestCreate(BaseModel):
    patient_identifier: str = Field(min_length=1, max_length=255)
    emergency_information: str = Field(min_length=3, max_length=5000)
    required_service: str = Field(min_length=2, max_length=255)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class HospitalMatchResponse(BaseModel):
    hospital_id: UUID
    hospital_name: str
    address: str
    distance_km: float
    matched_services: list[str]


class EmergencyRequestResponse(BaseModel):
    id: UUID
    doctor_id: UUID
    patient_identifier: str
    emergency_information: str
    required_service: str
    status: EmergencyStatus
    matches: list[HospitalMatchResponse] = []
    disclaimer: str = (
        "Coordination aid only. Never delay emergency services. "
        "Hospital availability must be confirmed directly."
    )
    created_at: datetime

    model_config = {"from_attributes": True}


class HospitalResponseUpdate(BaseModel):
    response_status: str = Field(pattern=r"^(pending|accepted|declined|no_capacity_confirmed|unable_to_confirm)$")
    response_note: str | None = Field(default=None, max_length=5000)
