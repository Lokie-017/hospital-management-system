from datetime import date, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.user import User, UserRole


def login(client: TestClient, email: str) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "A-strong-password-123"},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def setup_doctor_and_patient(
    client: TestClient,
    db_session: Session,
) -> tuple[dict, dict, str]:
    admin = User(
        email="admin-appointments@example.com",
        full_name="Synthetic Admin",
        password_hash=hash_password("A-strong-password-123"),
        role=UserRole.ADMIN,
        is_active=True,
    )
    db_session.add(admin)
    db_session.commit()
    admin_token = login(client, "admin-appointments@example.com")
    doctor_response = client.post(
        "/api/v1/doctors",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "email": "appointment-doctor@example.com",
            "full_name": "Appointment Doctor",
            "password": "A-strong-password-123",
            "specialization": "General Medicine",
            "qualification": "MBBS",
        },
    )
    assert doctor_response.status_code == 201

    patient_response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "appointment-patient@example.com",
            "full_name": "Appointment Patient",
            "password": "A-strong-password-123",
        },
    )
    assert patient_response.status_code == 201
    patient_profile = client.get(
        "/api/v1/patients/me",
        headers={
            "Authorization": f"Bearer {patient_response.json()['access_token']}",
        },
    ).json()
    return doctor_response.json(), patient_profile, patient_response.json()["access_token"]


def test_booking_requires_doctor_schedule_and_rejects_overlap(
    client: TestClient,
    db_session: Session,
) -> None:
    doctor, _, patient_token = setup_doctor_and_patient(client, db_session)
    doctor_token = login(client, "appointment-doctor@example.com")

    appointment_date = date.today() + timedelta(days=7)
    schedule_response = client.post(
        "/api/v1/appointments/schedules",
        headers={"Authorization": f"Bearer {doctor_token}"},
        json={
            "day_of_week": appointment_date.weekday(),
            "start_time": "09:00:00",
            "end_time": "17:00:00",
            "slot_minutes": 30,
        },
    )
    assert schedule_response.status_code == 201

    booking = {
        "doctor_id": doctor["id"],
        "appointment_date": appointment_date.isoformat(),
        "start_time": "10:00:00",
        "end_time": "10:30:00",
        "reason_for_visit": "Synthetic consultation",
    }
    first = client.post(
        "/api/v1/appointments",
        headers={"Authorization": f"Bearer {patient_token}"},
        json=booking,
    )
    assert first.status_code == 201

    overlap = client.post(
        "/api/v1/appointments",
        headers={"Authorization": f"Bearer {patient_token}"},
        json={
            **booking,
            "start_time": "10:15:00",
            "end_time": "10:45:00",
        },
    )
    assert overlap.status_code == 409


def test_booking_rejects_time_outside_schedule(
    client: TestClient,
    db_session: Session,
) -> None:
    doctor, _, patient_token = setup_doctor_and_patient(client, db_session)
    appointment_date = date.today() + timedelta(days=8)

    response = client.post(
        "/api/v1/appointments",
        headers={"Authorization": f"Bearer {patient_token}"},
        json={
            "doctor_id": doctor["id"],
            "appointment_date": appointment_date.isoformat(),
            "start_time": "10:00:00",
            "end_time": "10:30:00",
            "reason_for_visit": "Synthetic consultation",
        },
    )
    assert response.status_code == 409


def test_patient_can_reschedule_or_cancel(
    client: TestClient,
    db_session: Session,
) -> None:
    doctor, _, patient_token = setup_doctor_and_patient(client, db_session)
    doctor_token = login(client, "appointment-doctor@example.com")
    appointment_date = date.today() + timedelta(days=9)

    client.post(
        "/api/v1/appointments/schedules",
        headers={"Authorization": f"Bearer {doctor_token}"},
        json={
            "day_of_week": appointment_date.weekday(),
            "start_time": "09:00:00",
            "end_time": "17:00:00",
        },
    )
    created = client.post(
        "/api/v1/appointments",
        headers={"Authorization": f"Bearer {patient_token}"},
        json={
            "doctor_id": doctor["id"],
            "appointment_date": appointment_date.isoformat(),
            "start_time": "11:00:00",
            "end_time": "11:30:00",
            "reason_for_visit": "Synthetic consultation",
        },
    )
    assert created.status_code == 201

    rescheduled = client.patch(
        f"/api/v1/appointments/{created.json()['id']}",
        headers={"Authorization": f"Bearer {patient_token}"},
        json={"start_time": "12:00:00", "end_time": "12:30:00"},
    )
    assert rescheduled.status_code == 200

    cancelled = client.patch(
        f"/api/v1/appointments/{created.json()['id']}",
        headers={"Authorization": f"Bearer {patient_token}"},
        json={"status": "cancelled"},
    )
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"
