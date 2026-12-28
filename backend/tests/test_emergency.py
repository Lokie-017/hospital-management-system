from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.doctor import Doctor
from app.models.user import User, UserRole


def login(client: TestClient, email: str) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "A-strong-password-123"},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def setup_doctor_admin(
    db_session: Session,
) -> tuple[User, User]:
    admin = User(
        email="emergency-admin@example.com",
        full_name="Emergency Admin",
        password_hash=hash_password("A-strong-password-123"),
        role=UserRole.ADMIN,
        is_active=True,
    )
    doctor_user = User(
        email="emergency-doctor@example.com",
        full_name="Emergency Doctor",
        password_hash=hash_password("A-strong-password-123"),
        role=UserRole.DOCTOR,
        is_active=True,
    )
    db_session.add_all([admin, doctor_user])
    db_session.flush()
    doctor = Doctor(
        user_id=doctor_user.id,
        specialization="Emergency Medicine",
        qualification="MD",
    )
    db_session.add(doctor)
    db_session.commit()
    db_session.refresh(admin)
    db_session.refresh(doctor_user)
    return admin, doctor_user


def test_doctor_can_create_service_match_with_disclaimer(
    client: TestClient,
    db_session: Session,
) -> None:
    setup_doctor_admin(db_session)
    admin_token = login(client, "emergency-admin@example.com")
    doctor_token = login(client, "emergency-doctor@example.com")

    hospital = client.post(
        "/api/v1/emergency/hospitals",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "name": "Synthetic Trauma Hospital",
            "address": "Synthetic address",
            "latitude": 12.9716,
            "longitude": 77.5946,
            "phone": "+15550000020",
            "email": "synthetic@example.com",
            "services": ["Trauma Care", "Emergency Surgery"],
        },
    )
    assert hospital.status_code == 201

    request = client.post(
        "/api/v1/emergency/requests",
        headers={"Authorization": f"Bearer {doctor_token}"},
        json={
            "patient_identifier": "Synthetic Patient A",
            "emergency_information": "Synthetic emergency scenario",
            "required_service": "Trauma",
            "latitude": 12.972,
            "longitude": 77.595,
        },
    )
    assert request.status_code == 201
    body = request.json()
    assert len(body["matches"]) == 1
    assert "Never delay emergency services" in body["disclaimer"]
    assert "availability must be confirmed directly" in body["disclaimer"]


def test_request_with_no_matching_service_has_no_fabricated_matches(
    client: TestClient,
    db_session: Session,
) -> None:
    setup_doctor_admin(db_session)
    admin_token = login(client, "emergency-admin@example.com")
    doctor_token = login(client, "emergency-doctor@example.com")

    client.post(
        "/api/v1/emergency/hospitals",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "name": "Synthetic Pediatric Hospital",
            "address": "Synthetic address",
            "latitude": 13.0,
            "longitude": 77.6,
            "services": ["Pediatrics"],
        },
    )
    request = client.post(
        "/api/v1/emergency/requests",
        headers={"Authorization": f"Bearer {doctor_token}"},
        json={
            "patient_identifier": "Synthetic Patient B",
            "emergency_information": "Synthetic emergency scenario",
            "required_service": "Burn Care",
            "latitude": 12.9,
            "longitude": 77.5,
        },
    )
    assert request.status_code == 201
    assert request.json()["matches"] == []


def test_patient_cannot_create_emergency_request(
    client: TestClient,
) -> None:
    registration = client.post(
        "/api/v1/auth/register",
        json={
            "email": "emergency-patient@example.com",
            "full_name": "Emergency Patient",
            "password": "A-strong-password-123",
        },
    )
    response = client.post(
        "/api/v1/emergency/requests",
        headers={
            "Authorization": f"Bearer {registration.json()['access_token']}",
        },
        json={
            "patient_identifier": "Unauthorized",
            "emergency_information": "Synthetic",
            "required_service": "Trauma",
            "latitude": 12.9,
            "longitude": 77.5,
        },
    )
    assert response.status_code == 403
