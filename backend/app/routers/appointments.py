from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.dependencies.authentication import get_current_user
from app.models.appointment import Appointment, AppointmentStatus, DoctorSchedule
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.user import User, UserRole
from app.schemas.appointment import (
    AppointmentCreate,
    AppointmentResponse,
    AppointmentUpdate,
    ScheduleCreate,
    ScheduleResponse,
)
from app.services.appointment_service import (
    find_conflicting_appointment,
    find_patient_conflict,
    validate_schedule,
)


router = APIRouter(prefix="/appointments", tags=["appointments"])


@router.post("/schedules", response_model=ScheduleResponse, status_code=201)
def create_schedule(
    payload: ScheduleCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DoctorSchedule:
    if current_user.role not in {UserRole.DOCTOR, UserRole.ADMIN}:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    if current_user.role == UserRole.DOCTOR:
        doctor = current_user.doctor_profile
        if doctor is None:
            raise HTTPException(status_code=404, detail="Doctor profile not found")
    else:
        if payload.doctor_id is None:
            raise HTTPException(
                status_code=422,
                detail="Administrator schedule creation requires a doctor_id",
            )
        doctor = db.get(Doctor, payload.doctor_id)
        if doctor is None:
            raise HTTPException(status_code=404, detail="Doctor not found")

    schedule = DoctorSchedule(
        doctor_id=doctor.id,
        day_of_week=payload.day_of_week,
        start_time=payload.start_time,
        end_time=payload.end_time,
        slot_minutes=payload.slot_minutes,
        is_active=payload.is_active,
    )
    db.add(schedule)
    db.commit()
    db.refresh(schedule)
    return schedule


@router.get("/schedules/{doctor_id}", response_model=list[ScheduleResponse])
def get_schedules(doctor_id: UUID, db: Session = Depends(get_db)) -> list[DoctorSchedule]:
    if db.get(Doctor, doctor_id) is None:
        raise HTTPException(status_code=404, detail="Doctor not found")
    schedules = db.scalars(
        select(DoctorSchedule)
        .where(DoctorSchedule.doctor_id == doctor_id)
        .order_by(DoctorSchedule.day_of_week, DoctorSchedule.start_time)
    ).all()
    return list(schedules)


@router.post("", response_model=AppointmentResponse, status_code=201)
def create_appointment(
    payload: AppointmentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Appointment:
    if current_user.role != UserRole.PATIENT:
        raise HTTPException(status_code=403, detail="Only patients can book appointments")
    patient = current_user.patient_profile
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient profile not found")

    doctor = db.get(Doctor, payload.doctor_id)
    if doctor is None or not doctor.user.is_active or not doctor.is_available:
        raise HTTPException(status_code=404, detail="Doctor is unavailable")
    if not validate_schedule(
        db,
        doctor.id,
        payload.appointment_date,
        payload.start_time,
        payload.end_time,
    ):
        raise HTTPException(status_code=409, detail="Selected time is outside doctor availability")
    if find_conflicting_appointment(
        db,
        doctor.id,
        payload.appointment_date,
        payload.start_time,
        payload.end_time,
    ):
        raise HTTPException(status_code=409, detail="Doctor already has an appointment in this slot")
    if find_patient_conflict(
        db,
        patient.id,
        payload.appointment_date,
        payload.start_time,
        payload.end_time,
    ):
        raise HTTPException(status_code=409, detail="Patient already has an appointment in this slot")

    appointment = Appointment(
        patient_id=patient.id,
        doctor_id=doctor.id,
        appointment_date=payload.appointment_date,
        start_time=payload.start_time,
        end_time=payload.end_time,
        status=AppointmentStatus.PENDING,
        reason_for_visit=payload.reason_for_visit.strip(),
    )
    db.add(appointment)
    db.commit()
    db.refresh(appointment)
    return appointment


@router.get("/my", response_model=list[AppointmentResponse])
def list_my_appointments(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Appointment]:
    statement = select(Appointment)
    if current_user.role == UserRole.PATIENT:
        if current_user.patient_profile is None:
            raise HTTPException(status_code=404, detail="Patient profile not found")
        statement = statement.where(
            Appointment.patient_id == current_user.patient_profile.id
        )
    elif current_user.role == UserRole.DOCTOR:
        if current_user.doctor_profile is None:
            raise HTTPException(status_code=404, detail="Doctor profile not found")
        statement = statement.where(
            Appointment.doctor_id == current_user.doctor_profile.id
        )
    else:
        pass

    appointments = db.scalars(
        statement.order_by(Appointment.appointment_date.desc(), Appointment.start_time.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return list(appointments)


@router.patch("/{appointment_id}", response_model=AppointmentResponse)
def update_appointment(
    appointment_id: UUID,
    payload: AppointmentUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Appointment:
    appointment = db.get(Appointment, appointment_id)
    if appointment is None:
        raise HTTPException(status_code=404, detail="Appointment not found")

    is_patient = (
        current_user.role == UserRole.PATIENT
        and current_user.patient_profile is not None
        and appointment.patient_id == current_user.patient_profile.id
    )
    is_doctor = (
        current_user.role == UserRole.DOCTOR
        and current_user.doctor_profile is not None
        and appointment.doctor_id == current_user.doctor_profile.id
    )
    if not is_patient and not is_doctor and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    updates = payload.model_dump(exclude_unset=True)
    allowed_statuses = set(AppointmentStatus)
    if payload.status is not None and payload.status not in allowed_statuses:
        raise HTTPException(status_code=422, detail="Invalid appointment status")

    if is_patient and payload.status is not None:
        if payload.status not in {AppointmentStatus.CANCELLED}:
            raise HTTPException(status_code=403, detail="Patients may only cancel appointments")
    if is_doctor and payload.status is not None:
        if payload.status not in {
            AppointmentStatus.CONFIRMED,
            AppointmentStatus.COMPLETED,
            AppointmentStatus.REJECTED,
            AppointmentStatus.NO_SHOW,
        }:
            raise HTTPException(status_code=403, detail="Invalid doctor status transition")

    rescheduling = any(
        field in updates
        for field in ("appointment_date", "start_time", "end_time")
    )
    if rescheduling:
        if not (is_patient or current_user.role == UserRole.ADMIN):
            raise HTTPException(status_code=403, detail="Only patients may reschedule")
        new_date = updates.get("appointment_date", appointment.appointment_date)
        new_start = updates.get("start_time", appointment.start_time)
        new_end = updates.get("end_time", appointment.end_time)
        if new_end <= new_start:
            raise HTTPException(status_code=422, detail="Invalid appointment time")
        if not validate_schedule(db, appointment.doctor_id, new_date, new_start, new_end):
            raise HTTPException(status_code=409, detail="Selected time is outside doctor availability")
        if find_conflicting_appointment(
            db, appointment.doctor_id, new_date, new_start, new_end, appointment.id
        ):
            raise HTTPException(status_code=409, detail="Doctor already has an appointment in this slot")
        if find_patient_conflict(
            db,
            appointment.patient_id,
            new_date,
            new_start,
            new_end,
            appointment.id,
        ):
            raise HTTPException(status_code=409, detail="Patient already has an appointment in this slot")

    for field, value in updates.items():
        setattr(appointment, field, value)
    db.commit()
    db.refresh(appointment)
    return appointment
