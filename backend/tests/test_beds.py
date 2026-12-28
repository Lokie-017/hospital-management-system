from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.patient import Patient
from app.models.user import User, UserRole


def create_admin(db_session: Session) -> User:
    admin = User(
        email="bed-admin@example.com",
        full_name="Bed Administrator",
        password_hash=hash_password("A-strong-password-123"),
        role=UserRole.ADMIN,
        is_active=True,
    )
    db_session.add(admin)
    db_session.commit()
    db_session.refresh(admin)
    return admin


def login_admin(client: TestClient) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "bed-admin@example.com",
            "password": "A-strong-password-123",
        },
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def create_patient(db_session: Session, email: str) -> Patient:
    user = User(
        email=email,
        full_name="Synthetic Bed Patient",
        password_hash=hash_password("A-strong-password-123"),
        role=UserRole.PATIENT,
        is_active=True,
    )
    db_session.add(user)
    db_session.flush()
    patient = Patient(user_id=user.id)
    db_session.add(patient)
    db_session.commit()
    db_session.refresh(patient)
    return patient


def test_allocate_and_discharge_bed(
    client: TestClient,
    db_session: Session,
) -> None:
    create_admin(db_session)
    patient = create_patient(db_session, "bed-patient@example.com")
    token = login_admin(client)
    headers = {"Authorization": f"Bearer {token}"}

    bed_response = client.post(
        "/api/v1/beds",
        headers=headers,
        json={
            "bed_number": "A-101",
            "ward": "General Ward",
            "bed_type": "Standard",
            "status": "available",
        },
    )
    assert bed_response.status_code == 201
    bed = bed_response.json()

    admission_response = client.post(
        "/api/v1/beds/admissions",
        headers=headers,
        json={
            "patient_id": str(patient.id),
            "bed_id": bed["id"],
            "reason": "Synthetic admission",
        },
    )
    assert admission_response.status_code == 201
    admission = admission_response.json()

    bed_after = client.get("/api/v1/beds", headers=headers)
    assert bed_after.json()[0]["status"] == "occupied"

    discharge_response = client.post(
        f"/api/v1/beds/admissions/{admission['id']}/discharge",
        headers=headers,
        json={"discharge_notes": "Synthetic discharge"},
    )
    assert discharge_response.status_code == 200
    assert discharge_response.json()["status"] == "discharged"

    available_beds = client.get(
        "/api/v1/beds",
        headers=headers,
        params={"available_only": "true"},
    )
    assert available_beds.json()[0]["status"] == "available"


def test_cannot_allocate_same_bed_twice(
    client: TestClient,
    db_session: Session,
) -> None:
    create_admin(db_session)
    patient_one = create_patient(db_session, "bed-patient-one@example.com")
    patient_two = create_patient(db_session, "bed-patient-two@example.com")
    token = login_admin(client)
    headers = {"Authorization": f"Bearer {token}"}

    bed = client.post(
        "/api/v1/beds",
        headers=headers,
        json={
            "bed_number": "B-201",
            "ward": "ICU",
            "bed_type": "Critical",
        },
    ).json()

    first = client.post(
        "/api/v1/beds/admissions",
        headers=headers,
        json={
            "patient_id": str(patient_one.id),
            "bed_id": bed["id"],
            "reason": "First synthetic admission",
        },
    )
    assert first.status_code == 201

    second = client.post(
        "/api/v1/beds/admissions",
        headers=headers,
        json={
            "patient_id": str(patient_two.id),
            "bed_id": bed["id"],
            "reason": "Second synthetic admission",
        },
    )
    assert second.status_code == 409


def test_patient_cannot_have_two_active_admissions(
    client: TestClient,
    db_session: Session,
) -> None:
    create_admin(db_session)
    patient = create_patient(db_session, "bed-patient-three@example.com")
    token = login_admin(client)
    headers = {"Authorization": f"Bearer {token}"}

    bed_one = client.post(
        "/api/v1/beds",
        headers=headers,
        json={"bed_number": "C-301", "ward": "General", "bed_type": "Standard"},
    ).json()
    bed_two = client.post(
        "/api/v1/beds",
        headers=headers,
        json={"bed_number": "C-302", "ward": "General", "bed_type": "Standard"},
    ).json()

    first = client.post(
        "/api/v1/beds/admissions",
        headers=headers,
        json={
            "patient_id": str(patient.id),
            "bed_id": bed_one["id"],
            "reason": "Initial synthetic admission",
        },
    )
    assert first.status_code == 201

    second = client.post(
        "/api/v1/beds/admissions",
        headers=headers,
        json={
            "patient_id": str(patient.id),
            "bed_id": bed_two["id"],
            "reason": "Duplicate synthetic admission",
        },
    )
    assert second.status_code == 409
