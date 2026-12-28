from datetime import date, time, datetime
from uuid import UUID

from pydantic import BaseModel, Field, model_validator

from app.models.appointment import AppointmentStatus


class ScheduleCreate(BaseModel):
    doctor_id: UUID | None = None
    day_of_week: int = Field(ge=0, le=6)
    start_time: time
    end_time: time
    slot_minutes: int = Field(default=30, ge=15, le=240)
    is_active: bool = True

    @model_validator(mode="after")
    def validate_times(self) -> "ScheduleCreate":
        if self.end_time <= self.start_time:
            raise ValueError("Schedule end time must be after start time")
        return self


class ScheduleResponse(BaseModel):
    id: UUID
    doctor_id: UUID
    day_of_week: int
    start_time: time
    end_time: time
    slot_minutes: int
    is_active: bool

    model_config = {"from_attributes": True}


class AppointmentCreate(BaseModel):
    doctor_id: UUID
    appointment_date: date
    start_time: time
    end_time: time
    reason_for_visit: str = Field(min_length=3, max_length=1000)

    @model_validator(mode="after")
    def validate_times(self) -> "AppointmentCreate":
        if self.end_time <= self.start_time:
            raise ValueError("Appointment end time must be after start time")
        if self.appointment_date < date.today():
            raise ValueError("Appointment date cannot be in the past")
        return self


class AppointmentUpdate(BaseModel):
    appointment_date: date | None = None
    start_time: time | None = None
    end_time: time | None = None
    status: AppointmentStatus | None = None
    reason_for_visit: str | None = Field(default=None, min_length=3, max_length=1000)


class AppointmentResponse(BaseModel):
    id: UUID
    patient_id: UUID
    doctor_id: UUID
    appointment_date: date
    start_time: time
    end_time: time
    status: AppointmentStatus
    reason_for_visit: str
    created_at: datetime

    model_config = {"from_attributes": True}
