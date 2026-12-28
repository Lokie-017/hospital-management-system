from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.dependencies.permissions import require_roles
from app.models.appointment import Appointment, AppointmentStatus
from app.models.patient import Patient
from app.models.doctor import Doctor
from app.models.user import User, UserRole
from app.schemas.admin import (
    AccountStatusUpdate,
    AccountSummary,
    AppointmentSummary,
    DashboardStats,
)


router = APIRouter(prefix="/admin", tags=["administration"])


@router.get("/dashboard", response_model=DashboardStats)
def get_dashboard(
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    total_patients = db.scalar(select(func.count(Patient.id))) or 0
    active_patients = db.scalar(
        select(func.count(Patient.id))
        .join(Patient.user)
        .where(User.is_active == True)
    ) or 0
    total_doctors = db.scalar(select(func.count(Doctor.id))) or 0
    active_doctors = db.scalar(
        select(func.count(Doctor.id))
        .join(Doctor.user)
        .where(User.is_active == True)
    ) or 0
    total_appointments = db.scalar(select(func.count(Appointment.id))) or 0
    today = date.today()
    today_appointments = db.scalar(
        select(func.count(Appointment.id))
        .where(Appointment.appointment_date == today)
    ) or 0
    pending_appointments = db.scalar(
        select(func.count(Appointment.id))
        .where(Appointment.status == AppointmentStatus.PENDING)
    ) or 0
    confirmed_appointments = db.scalar(
        select(func.count(Appointment.id))
        .where(Appointment.status == AppointmentStatus.CONFIRMED)
    ) or 0
    completed_appointments = db.scalar(
        select(func.count(Appointment.id))
        .where(Appointment.status == AppointmentStatus.COMPLETED)
    ) or 0

    return {
        "total_patients": total_patients,
        "active_patients": active_patients,
        "total_doctors": total_doctors,
        "active_doctors": active_doctors,
        "total_appointments": total_appointments,
        "today_appointments": today_appointments,
        "pending_appointments": pending_appointments,
        "confirmed_appointments": confirmed_appointments,
        "completed_appointments": completed_appointments,
    }


@router.get("/accounts", response_model=list[AccountSummary])
def list_accounts(
    role: UserRole | None = None,
    active_only: bool = False,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> list[dict]:
    statement = select(User)
    if role is not None:
        statement = statement.where(User.role == role)
    if active_only:
        statement = statement.where(User.is_active == True)
    users = db.scalars(
        statement.order_by(User.full_name)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return [
        {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
            "is_active": user.is_active,
        }
        for user in users
    ]


@router.patch("/accounts/{account_id}/status", response_model=AccountSummary)
def update_account_status(
    account_id: UUID,
    payload: AccountStatusUpdate,
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    user = db.get(User, account_id)
    if user is None:
        raise HTTPException(status_code=404, detail="Account not found")
    if user.role == UserRole.ADMIN and user.id == current_user.id and not payload.is_active:
        raise HTTPException(status_code=422, detail="An administrator cannot deactivate their own account")

    user.is_active = payload.is_active
    db.commit()
    db.refresh(user)
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
        "is_active": user.is_active,
    }


@router.get("/appointments/recent", response_model=list[AppointmentSummary])
def list_recent_appointments(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> list[dict]:
    appointments = db.scalars(
        select(Appointment)
        .order_by(Appointment.appointment_date.desc(), Appointment.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return [
        {
            "id": appointment.id,
            "patient_id": appointment.patient_id,
            "doctor_id": appointment.doctor_id,
            "appointment_date": appointment.appointment_date,
            "status": appointment.status.value,
        }
        for appointment in appointments
    ]
