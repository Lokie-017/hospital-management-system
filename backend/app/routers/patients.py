from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.dependencies.authentication import get_current_user
from app.dependencies.permissions import require_roles
from app.models.patient import Patient
from app.models.user import User, UserRole
from app.schemas.patient import PatientResponse, PatientUpdate


router = APIRouter(prefix="/patients", tags=["patients"])


def serialize_patient(patient: Patient) -> dict:
    return {
        "id": patient.id,
        "user_id": patient.user_id,
        "full_name": patient.user.full_name,
        "email": patient.user.email,
        "date_of_birth": patient.date_of_birth,
        "gender": patient.gender,
        "phone_number": patient.phone_number,
        "address": patient.address,
        "emergency_contact_name": patient.emergency_contact_name,
        "emergency_contact_phone": patient.emergency_contact_phone,
        "registration_date": patient.created_at,
    }


def get_patient_for_user(db: Session, user: User) -> Patient:
    patient = db.scalar(select(Patient).where(Patient.user_id == user.id))
    if patient is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Patient profile not found",
        )
    return patient


@router.get("/me", response_model=PatientResponse)
def get_my_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    if current_user.role != UserRole.PATIENT:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Patient profile access is restricted",
        )
    return serialize_patient(get_patient_for_user(db, current_user))


@router.put("/me", response_model=PatientResponse)
def update_my_profile(
    payload: PatientUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    if current_user.role != UserRole.PATIENT:
        raise HTTPException(status_code=403, detail="Patient profile access is restricted")

    patient = get_patient_for_user(db, current_user)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(patient, field, value)
    db.commit()
    db.refresh(patient)
    return serialize_patient(patient)


@router.get("", response_model=list[PatientResponse])
def list_patients(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> list[dict]:
    patients = db.scalars(
        select(Patient)
        .join(Patient.user)
        .order_by(User.full_name)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return [serialize_patient(patient) for patient in patients]


@router.get("/{patient_id}", response_model=PatientResponse)
def get_patient(
    patient_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    patient = db.get(Patient, patient_id)
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient profile not found")

    if current_user.role != UserRole.ADMIN and patient.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    return serialize_patient(patient)
