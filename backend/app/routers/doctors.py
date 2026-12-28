from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.database.connection import get_db
from app.dependencies.authentication import get_current_user
from app.dependencies.permissions import require_roles
from app.models.department import Department
from app.models.doctor import Doctor
from app.models.user import User, UserRole
from app.schemas.doctor import (
    DoctorCreate,
    DoctorResponse,
    DoctorUpdate,
)


router = APIRouter(prefix="/doctors", tags=["doctors"])


def serialize_doctor(doctor: Doctor) -> dict:
    department = None
    if doctor.department is not None:
        department = {
            "id": doctor.department.id,
            "name": doctor.department.name,
            "description": doctor.department.description,
            "is_active": doctor.department.is_active,
        }
    return {
        "id": doctor.id,
        "user_id": doctor.user_id,
        "full_name": doctor.user.full_name,
        "email": doctor.user.email,
        "is_active": doctor.user.is_active,
        "department": department,
        "specialization": doctor.specialization,
        "qualification": doctor.qualification,
        "experience_years": doctor.experience_years,
        "consultation_fee": Decimal(str(doctor.consultation_fee)),
        "phone_number": doctor.phone_number,
        "bio": doctor.bio,
        "is_available": doctor.is_available,
    }


@router.get("", response_model=list[DoctorResponse])
def list_doctors(
    specialization: str | None = None,
    department_id: UUID | None = None,
    available_only: bool = True,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[dict]:
    statement = select(Doctor).join(Doctor.user)
    statement = statement.where(User.is_active == True)
    if available_only:
        statement = statement.where(Doctor.is_available == True)
    if specialization:
        statement = statement.where(
            Doctor.specialization.ilike(f"%{specialization}%")
        )
    if department_id:
        statement = statement.where(Doctor.department_id == department_id)

    doctors = db.scalars(
        statement.order_by(User.full_name)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return [serialize_doctor(doctor) for doctor in doctors]


@router.get("/{doctor_id}", response_model=DoctorResponse)
def get_doctor(doctor_id: UUID, db: Session = Depends(get_db)) -> dict:
    doctor = db.get(Doctor, doctor_id)
    if doctor is None or not doctor.user.is_active:
        raise HTTPException(status_code=404, detail="Doctor not found")
    return serialize_doctor(doctor)


@router.post("", response_model=DoctorResponse, status_code=201)
def create_doctor(
    payload: DoctorCreate,
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    email = payload.email.lower()
    if db.scalar(select(User).where(User.email == email)) is not None:
        raise HTTPException(status_code=409, detail="Email already registered")

    if payload.department_id is not None:
        department = db.get(Department, payload.department_id)
        if department is None:
            raise HTTPException(status_code=404, detail="Department not found")

    user = User(
        email=email,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role=UserRole.DOCTOR,
        is_active=True,
    )
    db.add(user)
    db.flush()
    doctor = Doctor(
        user_id=user.id,
        department_id=payload.department_id,
        specialization=payload.specialization.strip(),
        qualification=payload.qualification.strip(),
        experience_years=payload.experience_years,
        consultation_fee=payload.consultation_fee,
        phone_number=payload.phone_number,
        bio=payload.bio,
        is_available=True,
    )
    db.add(doctor)
    db.commit()
    db.refresh(doctor)
    return serialize_doctor(doctor)


@router.patch("/{doctor_id}", response_model=DoctorResponse)
def update_doctor(
    doctor_id: UUID,
    payload: DoctorUpdate,
    current_user: User = Depends(require_roles(UserRole.ADMIN, UserRole.DOCTOR)),
    db: Session = Depends(get_db),
) -> dict:
    doctor = db.get(Doctor, doctor_id)
    if doctor is None:
        raise HTTPException(status_code=404, detail="Doctor not found")
    if current_user.role == UserRole.DOCTOR and current_user.id != doctor.user_id:
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    updates = payload.model_dump(exclude_unset=True)
    department_id = updates.get("department_id")
    if department_id is not None and db.get(Department, department_id) is None:
        raise HTTPException(status_code=404, detail="Department not found")

    for field, value in updates.items():
        setattr(doctor, field, value)
    db.commit()
    db.refresh(doctor)
    return serialize_doctor(doctor)


@router.patch("/{doctor_id}/status", response_model=DoctorResponse)
def update_doctor_status(
    doctor_id: UUID,
    is_active: bool,
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    doctor = db.get(Doctor, doctor_id)
    if doctor is None:
        raise HTTPException(status_code=404, detail="Doctor not found")

    doctor.user.is_active = is_active
    db.commit()
    db.refresh(doctor)
    return serialize_doctor(doctor)
