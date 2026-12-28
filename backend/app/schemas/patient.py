from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.models.patient import PatientGender


class PatientUpdate(BaseModel):
    date_of_birth: date | None = None
    gender: PatientGender = PatientGender.UNKNOWN
    phone_number: str | None = Field(default=None, max_length=32)
    address: str | None = Field(default=None, max_length=2000)
    emergency_contact_name: str | None = Field(default=None, max_length=255)
    emergency_contact_phone: str | None = Field(default=None, max_length=32)

    @field_validator("date_of_birth")
    @classmethod
    def date_of_birth_must_not_be_future(cls, value: date | None) -> date | None:
        if value is not None and value > date.today():
            raise ValueError("Date of birth cannot be in the future")
        return value


class PatientResponse(BaseModel):
    id: UUID
    user_id: UUID
    full_name: str
    email: EmailStr
    date_of_birth: date | None
    gender: PatientGender
    phone_number: str | None
    address: str | None
    emergency_contact_name: str | None
    emergency_contact_phone: str | None
    registration_date: datetime

    model_config = {"from_attributes": True}
