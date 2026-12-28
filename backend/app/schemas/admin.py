from datetime import date
from uuid import UUID

from pydantic import BaseModel

from app.models.user import UserRole


class DashboardStats(BaseModel):
    total_patients: int
    active_patients: int
    total_doctors: int
    active_doctors: int
    total_appointments: int
    today_appointments: int
    pending_appointments: int
    confirmed_appointments: int
    completed_appointments: int


class AccountStatusUpdate(BaseModel):
    is_active: bool


class AccountSummary(BaseModel):
    id: UUID
    email: str
    full_name: str
    role: UserRole
    is_active: bool


class AppointmentSummary(BaseModel):
    id: UUID
    patient_id: UUID
    doctor_id: UUID
    appointment_date: date
    status: str
