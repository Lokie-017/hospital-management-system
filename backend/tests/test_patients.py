from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.user import User, UserRole


def register_patient(client: TestClient, email: str = "patient-profile@example.com") -> dict:
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "Synthetic Patient",
            "password": "A-strong-password-123",
        },
    )
    assert response.status_code == 201
    return response.json()


def test_patient_can_read_and_update_own_profile(client: TestClient) -> None:
    tokens = register_patient(client)
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    read_response = client.get("/api/v1/patients/me", headers=headers)
    assert read_response.status_code == 200
    assert read_response.json()["email"] == "patient-profile@example.com"

    update_response = client.put(
        "/api/v1/patients/me",
        headers=headers,
        json={
            "date_of_birth": "1995-06-15",
            "gender": "other",
            "phone_number": "+15550000001",
            "address": "Synthetic address",
            "emergency_contact_name": "Synthetic Contact",
            "emergency_contact_phone": "+15550000002",
        },
    )
    assert update_response.status_code == 200
    assert update_response.json()["gender"] == "other"
    assert update_response.json()["phone_number"] == "+15550000001"


def test_patient_profile_rejects_future_birth_date(client: TestClient) -> None:
    tokens = register_patient(client, "future-date@example.com")
    response = client.put(
        "/api/v1/patients/me",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
        json={"date_of_birth": "2099-01-01"},
    )
    assert response.status_code == 422


def test_doctor_cannot_access_other_patient_profile(
    client: TestClient,
    db_session: Session,
) -> None:
    patient_tokens = register_patient(client, "private-patient@example.com")
    patient_me = client.get(
        "/api/v1/patients/me",
        headers={"Authorization": f"Bearer {patient_tokens['access_token']}"},
    )
    patient_id = patient_me.json()["id"]

    doctor = User(
        email="doctor@example.com",
        full_name="Synthetic Doctor",
        password_hash=hash_password("A-strong-password-123"),
        role=UserRole.DOCTOR,
        is_active=True,
    )
    db_session.add(doctor)
    db_session.commit()

    doctor_login = client.post(
        "/api/v1/auth/login",
        json={
            "email": "doctor@example.com",
            "password": "A-strong-password-123",
        },
    )
    assert doctor_login.status_code == 200

    response = client.get(
        f"/api/v1/patients/{patient_id}",
        headers={
            "Authorization": f"Bearer {doctor_login.json()['access_token']}",
        },
    )
    assert response.status_code == 403
