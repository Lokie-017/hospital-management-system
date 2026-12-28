from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.user import User, UserRole


def create_admin(db_session: Session) -> User:
    admin = User(
        email="admin-doctors@example.com",
        full_name="Synthetic Admin",
        password_hash=hash_password("A-strong-password-123"),
        role=UserRole.ADMIN,
        is_active=True,
    )
    db_session.add(admin)
    db_session.commit()
    db_session.refresh(admin)
    return admin


def login(client: TestClient, email: str, password: str) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def test_admin_creates_department_and_doctor(
    client: TestClient,
    db_session: Session,
) -> None:
    create_admin(db_session)
    admin_token = login(
        client,
        "admin-doctors@example.com",
        "A-strong-password-123",
    )
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    department_response = client.post(
        "/api/v1/departments",
        headers=admin_headers,
        json={
            "name": "Cardiology",
            "description": "Heart and cardiovascular care",
            "is_active": True,
        },
    )
    assert department_response.status_code == 201
    department_id = department_response.json()["id"]

    doctor_response = client.post(
        "/api/v1/doctors",
        headers=admin_headers,
        json={
            "email": "doctor-cardio@example.com",
            "full_name": "Synthetic Cardiologist",
            "password": "A-strong-password-123",
            "department_id": department_id,
            "specialization": "Cardiology",
            "qualification": "MD",
            "experience_years": 12,
            "consultation_fee": "750.00",
            "phone_number": "+15550000010",
            "bio": "Synthetic professional profile",
        },
    )
    assert doctor_response.status_code == 201
    assert doctor_response.json()["specialization"] == "Cardiology"

    public_response = client.get(
        "/api/v1/doctors",
        params={"specialization": "Cardio", "available_only": "true"},
    )
    assert public_response.status_code == 200
    assert len(public_response.json()) == 1


def test_patient_cannot_create_doctor(
    client: TestClient,
) -> None:
    register_response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "patient-doctor-create@example.com",
            "full_name": "Synthetic Patient",
            "password": "A-strong-password-123",
        },
    )
    token = register_response.json()["access_token"]

    response = client.post(
        "/api/v1/doctors",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "email": "unauthorized-doctor@example.com",
            "full_name": "Unauthorized Doctor",
            "password": "A-strong-password-123",
            "specialization": "General Medicine",
            "qualification": "MBBS",
        },
    )
    assert response.status_code == 403


def test_doctor_can_update_only_own_profile(
    client: TestClient,
    db_session: Session,
) -> None:
    create_admin(db_session)
    admin_token = login(
        client,
        "admin-doctors@example.com",
        "A-strong-password-123",
    )
    created = client.post(
        "/api/v1/doctors",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "email": "own-profile@example.com",
            "full_name": "Synthetic Doctor",
            "password": "A-strong-password-123",
            "specialization": "Neurology",
            "qualification": "MD",
        },
    )
    assert created.status_code == 201
    doctor_id = created.json()["id"]

    doctor_token = login(
        client,
        "own-profile@example.com",
        "A-strong-password-123",
    )
    own_update = client.patch(
        f"/api/v1/doctors/{doctor_id}",
        headers={"Authorization": f"Bearer {doctor_token}"},
        json={"bio": "Updated synthetic bio", "is_available": False},
    )
    assert own_update.status_code == 200
    assert own_update.json()["bio"] == "Updated synthetic bio"

    second_doctor = client.post(
        "/api/v1/doctors",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "email": "second-doctor@example.com",
            "full_name": "Second Synthetic Doctor",
            "password": "A-strong-password-123",
            "specialization": "Orthopedics",
            "qualification": "MS",
        },
    )
    second_doctor_id = second_doctor.json()["id"]

    forbidden = client.patch(
        f"/api/v1/doctors/{second_doctor_id}",
        headers={"Authorization": f"Bearer {doctor_token}"},
        json={"bio": "Not allowed"},
    )
    assert forbidden.status_code == 403
