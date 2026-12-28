from datetime import date, time
from uuid import UUID

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from app.models.appointment import Appointment, AppointmentStatus, DoctorSchedule


ACTIVE_STATUSES = (
    AppointmentStatus.PENDING,
    AppointmentStatus.CONFIRMED,
)


def find_conflicting_appointment(
    db: Session,
    doctor_id: UUID,
    appointment_date: date,
    start_time: time,
    end_time: time,
    exclude_id: UUID | None = None,
) -> Appointment | None:
    statement = select(Appointment).where(
        Appointment.doctor_id == doctor_id,
        Appointment.appointment_date == appointment_date,
        Appointment.status.in_(ACTIVE_STATUSES),
        Appointment.start_time < end_time,
        Appointment.end_time > start_time,
    )
    if exclude_id is not None:
        statement = statement.where(Appointment.id != exclude_id)
    return db.scalar(statement)


def find_patient_conflict(
    db: Session,
    patient_id: UUID,
    appointment_date: date,
    start_time: time,
    end_time: time,
    exclude_id: UUID | None = None,
) -> Appointment | None:
    statement = select(Appointment).where(
        Appointment.patient_id == patient_id,
        Appointment.appointment_date == appointment_date,
        Appointment.status.in_(ACTIVE_STATUSES),
        Appointment.start_time < end_time,
        Appointment.end_time > start_time,
    )
    if exclude_id is not None:
        statement = statement.where(Appointment.id != exclude_id)
    return db.scalar(statement)


def validate_schedule(
    db: Session,
    doctor_id: UUID,
    appointment_date: date,
    start_time: time,
    end_time: time,
) -> bool:
    schedule = db.scalar(
        select(DoctorSchedule).where(
            DoctorSchedule.doctor_id == doctor_id,
            DoctorSchedule.day_of_week == appointment_date.weekday(),
            DoctorSchedule.is_active == True,
            DoctorSchedule.start_time <= start_time,
            DoctorSchedule.end_time >= end_time,
        )
    )
    return schedule is not None
