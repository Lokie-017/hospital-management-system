from datetime import date, time

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.appointment import Appointment, AppointmentStatus
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.user import User, UserRole


def login(client: TestClient, email: str) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "A-strong-password-123"},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def create_clinical_users(
    db_session: Session,
    client: TestClient,
) -> tuple[User, User, User, Appointment]:
    patient_user = User(
        email="clinical-patient@example.com",
        full_name="Clinical Patient",
        password_hash=hash_password("A-strong-password-123"),
        role=UserRole.PATIENT,
        is_active=True,
    )
    doctor_user = User(
        email="clinical-doctor@example.com",
        full_name="Clinical Doctor",
        password_hash=hash_password("A-strong-password-123"),
        role=UserRole.DOCTOR,
        is_active=True,
    )
    admin_user = User(
        email="clinical-admin@example.com",
        full_name="Clinical Admin",
        password_hash=hash_password("A-strong-password-123"),
        role=UserRole.ADMIN,
        is_active=True,
    )
    db_session.add_all([patient_user, doctor_user, admin_user])
    db_session.flush()

    patient = Patient(user_id=patient_user.id)
    doctor = Doctor(
        user_id=doctor_user.id,
        specialization="Internal Medicine",
        qualification="MD",
        experience_years=5,
    )
    db_session.add_all([patient, doctor])
    db_session.flush()

    appointment = Appointment(
        patient_id=patient.id,
        doctor_id=doctor.id,
        appointment_date=date.today(),
        start_time=time(10, 0),
        end_time=time(10, 30),
        status=AppointmentStatus.CONFIRMED,
        reason_for_visit="Synthetic clinical visit",
    )
    db_session.add(appointment)
    db_session.commit()
    db_session.refresh(appointment)
    return patient_user, doctor_user, admin_user, appointment


def test_authorized_doctor_can_create_record_and_prescription(
    client: TestClient,
    db_session: Session,
) -> None:
    _, _, _, appointment = create_clinical_users(db_session, client)
    doctor_token = login(client, "clinical-doctor@example.com")

    record_response = client.post(
        "/api/v1/medical/records",
        headers={"Authorization": f"Bearer {doctor_token}"},
        json={
            "appointment_id": str(appointment.id),
            "symptoms": "Synthetic fever and fatigue",
            "clinical_notes": "Synthetic examination notes",
            "diagnosis": "Synthetic observation",
            "treatment_details": "Synthetic rest guidance",
        },
    )
    assert record_response.status_code == 201
    record = record_response.json()

    prescription_response = client.post(
        "/api/v1/medical/prescriptions",
        headers={"Authorization": f"Bearer {doctor_token}"},
        json={
            "medical_record_id": record["id"],
            "instructions": "Take exactly as directed",
            "items": [
                {
                    "medicine_name": "Synthetic medicine",
                    "dosage": "1 tablet",
                    "frequency": "Once daily",
                    "duration": "3 days",
                    "quantity": 3,
                    "additional_instructions": "Synthetic instructions",
                }
            ],
        },
    )
    assert prescription_response.status_code == 201

    patient_token = login(client, "clinical-patient@example.com")
    patient_record = client.get(
        f"/api/v1/medical/records/{record['id']}",
        headers={"Authorization": f"Bearer {patient_token}"},
    )
    assert patient_record.status_code == 200

    patient_prescription = client.get(
        f"/api/v1/medical/prescriptions/{prescription_response.json()['id']}",
        headers={"Authorization": f"Bearer {patient_token}"},
    )
    assert patient_prescription.status_code == 200


def test_update_requires_authorized_doctor(
    client: TestClient,
    db_session: Session,
) -> None:
    _, _, _, appointment = create_clinical_users(db_session, client)
    doctor_token = login(client, "clinical-doctor@example.com")
    record = client.post(
        "/api/v1/medical/records",
        headers={"Authorization": f"Bearer {doctor_token}"},
        json={
            "appointment_id": str(appointment.id),
            "symptoms": "Synthetic symptoms",
            "diagnosis": "Initial synthetic diagnosis",
        },
    ).json()

    updated = client.patch(
        f"/api/v1/medical/records/{record['id']}",
        headers={"Authorization": f"Bearer {doctor_token}"},
        json={
            "diagnosis": "Updated synthetic diagnosis",
            "treatment_details": "Updated synthetic treatment",
        },
    )
    assert updated.status_code == 200
    assert updated.json()["diagnosis"] == "Updated synthetic diagnosis"


def test_admin_cannot_view_clinical_records(
    client: TestClient,
    db_session: Session,
) -> None:
    _, _, _, appointment = create_clinical_users(db_session, client)
    doctor_token = login(client, "clinical-doctor@example.com")
    record = client.post(
        "/api/v1/medical/records",
        headers={"Authorization": f"Bearer {doctor_token}"},
        json={
            "appointment_id": str(appointment.id),
            "symptoms": "Synthetic symptoms",
        },
    ).json()
    admin_token = login(client, "clinical-admin@example.com")

    response = client.get(
        f"/api/v1/medical/records/{record['id']}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 403
