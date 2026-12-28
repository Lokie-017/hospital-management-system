from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.dependencies.authentication import get_current_user
from app.models.appointment import Appointment
from app.models.medical_record import Diagnosis, MedicalRecord, MedicalRecordAudit
from app.models.prescription import Prescription, PrescriptionItem
from app.models.user import User, UserRole
from app.schemas.medical import (
    MedicalRecordCreate,
    MedicalRecordResponse,
    MedicalRecordUpdate,
    PrescriptionCreate,
    PrescriptionResponse,
)


router = APIRouter(prefix="/medical", tags=["medical-records"])


def authorize_doctor_for_appointment(
    db: Session,
    doctor_user: User,
    appointment_id: UUID,
    patient_id: UUID | None = None,
) -> Appointment:
    if doctor_user.role != UserRole.DOCTOR or doctor_user.doctor_profile is None:
        raise HTTPException(status_code=403, detail="Doctor access required")
    appointment = db.get(Appointment, appointment_id)
    if (
        appointment is None
        or appointment.doctor_id != doctor_user.doctor_profile.id
        or (patient_id is not None and appointment.patient_id != patient_id)
    ):
        raise HTTPException(status_code=403, detail="Appointment not authorized")
    return appointment


def serialize_record(record: MedicalRecord) -> dict:
    diagnosis = record.diagnosis.diagnosis if record.diagnosis is not None else None
    return {
        "id": record.id,
        "patient_id": record.patient_id,
        "doctor_id": record.doctor_id,
        "appointment_id": record.appointment_id,
        "symptoms": record.symptoms,
        "clinical_notes": record.clinical_notes,
        "diagnosis": diagnosis,
        "treatment_details": record.treatment_details,
        "created_at": record.created_at,
        "updated_at": record.updated_at,
    }


@router.post("/records", response_model=MedicalRecordResponse, status_code=201)
def create_medical_record(
    payload: MedicalRecordCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    appointment = authorize_doctor_for_appointment(
        db,
        current_user,
        payload.appointment_id,
    )
    existing = db.scalar(
        select(MedicalRecord).where(
            MedicalRecord.appointment_id == payload.appointment_id
        )
    )
    if existing is not None:
        raise HTTPException(status_code=409, detail="Medical record already exists")

    record = MedicalRecord(
        patient_id=appointment.patient_id,
        doctor_id=appointment.doctor_id,
        appointment_id=appointment.id,
        symptoms=payload.symptoms.strip(),
        clinical_notes=payload.clinical_notes,
        treatment_details=payload.treatment_details,
    )
    db.add(record)
    db.flush()
    if payload.diagnosis is not None:
        db.add(Diagnosis(
            medical_record_id=record.id,
            diagnosis=payload.diagnosis.strip(),
        ))
    db.add(MedicalRecordAudit(
        medical_record_id=record.id,
        doctor_id=appointment.doctor_id,
        action="create",
        previous_value=None,
        new_value=payload.model_dump_json(),
    ))
    db.commit()
    db.refresh(record)
    return serialize_record(record)


@router.get("/records/{record_id}", response_model=MedicalRecordResponse)
def get_medical_record(
    record_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    record = db.get(MedicalRecord, record_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Medical record not found")
    if current_user.role == UserRole.PATIENT:
        if current_user.patient_profile is None or record.patient_id != current_user.patient_profile.id:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
    elif current_user.role == UserRole.DOCTOR:
        if current_user.doctor_profile is None or record.doctor_id != current_user.doctor_profile.id:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
    else:
        raise HTTPException(status_code=403, detail="Clinical records are restricted")
    return serialize_record(record)


@router.patch("/records/{record_id}", response_model=MedicalRecordResponse)
def update_medical_record(
    record_id: UUID,
    payload: MedicalRecordUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    record = db.get(MedicalRecord, record_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Medical record not found")
    if (
        current_user.role != UserRole.DOCTOR
        or current_user.doctor_profile is None
        or record.doctor_id != current_user.doctor_profile.id
    ):
        raise HTTPException(status_code=403, detail="Only the authorized doctor can update this record")

    previous = serialize_record(record)
    updates = payload.model_dump(exclude_unset=True)
    diagnosis_value = updates.pop("diagnosis", None)
    for field, value in updates.items():
        setattr(record, field, value)

    if diagnosis_value is not None:
        if record.diagnosis is None:
            db.add(Diagnosis(
                medical_record_id=record.id,
                diagnosis=diagnosis_value.strip(),
            ))
        else:
            record.diagnosis.diagnosis = diagnosis_value.strip()

    db.flush()
    db.add(MedicalRecordAudit(
        medical_record_id=record.id,
        doctor_id=record.doctor_id,
        action="update",
        previous_value=str(previous),
        new_value=payload.model_dump_json(),
    ))
    db.commit()
    db.refresh(record)
    return serialize_record(record)


def serialize_prescription(prescription: Prescription) -> dict:
    return {
        "id": prescription.id,
        "patient_id": prescription.patient_id,
        "doctor_id": prescription.doctor_id,
        "medical_record_id": prescription.medical_record_id,
        "instructions": prescription.instructions,
        "prescription_date": prescription.created_at,
        "items": [
            {
                "id": item.id,
                "medicine_name": item.medicine_name,
                "dosage": item.dosage,
                "frequency": item.frequency,
                "duration": item.duration,
                "quantity": item.quantity,
                "additional_instructions": item.additional_instructions,
            }
            for item in prescription.items
        ],
    }


@router.post("/prescriptions", response_model=PrescriptionResponse, status_code=201)
def create_prescription(
    payload: PrescriptionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    record = db.get(MedicalRecord, payload.medical_record_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Medical record not found")
    if (
        current_user.role != UserRole.DOCTOR
        or current_user.doctor_profile is None
        or record.doctor_id != current_user.doctor_profile.id
    ):
        raise HTTPException(status_code=403, detail="Only the authorized doctor can prescribe")

    prescription = Prescription(
        patient_id=record.patient_id,
        doctor_id=record.doctor_id,
        medical_record_id=record.id,
        instructions=payload.instructions,
    )
    db.add(prescription)
    db.flush()
    for item in payload.items:
        db.add(PrescriptionItem(
            prescription_id=prescription.id,
            medicine_name=item.medicine_name,
            dosage=item.dosage,
            frequency=item.frequency,
            duration=item.duration,
            quantity=item.quantity,
            additional_instructions=item.additional_instructions,
        ))
    db.commit()
    db.refresh(prescription)
    return serialize_prescription(prescription)


@router.get("/prescriptions/{prescription_id}", response_model=PrescriptionResponse)
def get_prescription(
    prescription_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    prescription = db.get(Prescription, prescription_id)
    if prescription is None:
        raise HTTPException(status_code=404, detail="Prescription not found")
    if current_user.role == UserRole.PATIENT:
        if current_user.patient_profile is None or prescription.patient_id != current_user.patient_profile.id:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
    elif current_user.role == UserRole.DOCTOR:
        if current_user.doctor_profile is None or prescription.doctor_id != current_user.doctor_profile.id:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
    else:
        raise HTTPException(status_code=403, detail="Prescriptions are restricted")
    return serialize_prescription(prescription)
