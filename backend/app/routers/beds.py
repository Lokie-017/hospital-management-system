from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.dependencies.permissions import require_roles
from app.models.bed import Admission, AdmissionStatus, Bed, BedStatus
from app.models.department import Department
from app.models.patient import Patient
from app.models.user import User, UserRole
from app.schemas.bed import (
    AdmissionCreate,
    AdmissionResponse,
    BedCreate,
    BedResponse,
    BedUpdate,
    DischargeRequest,
)


router = APIRouter(prefix="/beds", tags=["beds"])


@router.post("", response_model=BedResponse, status_code=201)
def create_bed(
    payload: BedCreate,
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> Bed:
    if db.scalar(select(Bed).where(Bed.bed_number == payload.bed_number.strip())):
        raise HTTPException(status_code=409, detail="Bed number already exists")
    if payload.department_id is not None and db.get(Department, payload.department_id) is None:
        raise HTTPException(status_code=404, detail="Department not found")

    bed = Bed(
        bed_number=payload.bed_number.strip(),
        ward=payload.ward.strip(),
        bed_type=payload.bed_type.strip(),
        department_id=payload.department_id,
        status=payload.status,
    )
    db.add(bed)
    db.commit()
    db.refresh(bed)
    return bed


@router.get("", response_model=list[BedResponse])
def list_beds(
    available_only: bool = False,
    ward: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> list[Bed]:
    statement = select(Bed)
    if available_only:
        statement = statement.where(Bed.status == BedStatus.AVAILABLE)
    if ward:
        statement = statement.where(Bed.ward.ilike(f"%{ward}%"))
    beds = db.scalars(
        statement.order_by(Bed.ward, Bed.bed_number)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return list(beds)


@router.patch("/{bed_id}", response_model=BedResponse)
def update_bed(
    bed_id: UUID,
    payload: BedUpdate,
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> Bed:
    bed = db.get(Bed, bed_id)
    if bed is None:
        raise HTTPException(status_code=404, detail="Bed not found")

    updates = payload.model_dump(exclude_unset=True)
    if "department_id" in updates and updates["department_id"] is not None:
        if db.get(Department, updates["department_id"]) is None:
            raise HTTPException(status_code=404, detail="Department not found")
    if "bed_number" in updates:
        bed_number = updates["bed_number"].strip()
        existing = db.scalar(
            select(Bed).where(Bed.bed_number == bed_number, Bed.id != bed_id)
        )
        if existing is not None:
            raise HTTPException(status_code=409, detail="Bed number already exists")

    for field, value in updates.items():
        setattr(bed, field, value.strip() if isinstance(value, str) else value)
    db.commit()
    db.refresh(bed)
    return bed


@router.post("/admissions", response_model=AdmissionResponse, status_code=201)
def admit_patient(
    payload: AdmissionCreate,
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> Admission:
    patient = db.get(Patient, payload.patient_id)
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    bed = db.get(Bed, payload.bed_id)
    if bed is None:
        raise HTTPException(status_code=404, detail="Bed not found")
    if bed.status != BedStatus.AVAILABLE:
        raise HTTPException(status_code=409, detail="Bed is not available")

    active_bed_admission = db.scalar(
        select(Admission).where(
            Admission.bed_id == bed.id,
            Admission.status == AdmissionStatus.ACTIVE,
        )
    )
    if active_bed_admission is not None:
        raise HTTPException(status_code=409, detail="Bed already has an active admission")

    active_patient_admission = db.scalar(
        select(Admission).where(
            Admission.patient_id == patient.id,
            Admission.status == AdmissionStatus.ACTIVE,
        )
    )
    if active_patient_admission is not None:
        raise HTTPException(status_code=409, detail="Patient already has an active admission")

    admission = Admission(
        patient_id=patient.id,
        bed_id=bed.id,
        admitted_at=datetime.now(timezone.utc),
        reason=payload.reason.strip(),
        status=AdmissionStatus.ACTIVE,
    )
    bed.status = BedStatus.OCCUPIED
    db.add(admission)
    db.commit()
    db.refresh(admission)
    return admission


@router.post("/admissions/{admission_id}/discharge", response_model=AdmissionResponse)
def discharge_patient(
    admission_id: UUID,
    payload: DischargeRequest,
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> Admission:
    admission = db.get(Admission, admission_id)
    if admission is None:
        raise HTTPException(status_code=404, detail="Admission not found")
    if admission.status != AdmissionStatus.ACTIVE:
        raise HTTPException(status_code=409, detail="Admission is not active")

    admission.status = AdmissionStatus.DISCHARGED
    admission.discharged_at = datetime.now(timezone.utc)
    admission.discharge_notes = payload.discharge_notes
    admission.bed.status = BedStatus.AVAILABLE
    db.commit()
    db.refresh(admission)
    return admission


@router.get("/admissions", response_model=list[AdmissionResponse])
def list_admissions(
    active_only: bool = False,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> list[Admission]:
    statement = select(Admission)
    if active_only:
        statement = statement.where(Admission.status == AdmissionStatus.ACTIVE)
    admissions = db.scalars(
        statement.order_by(Admission.admitted_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return list(admissions)
