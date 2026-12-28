from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.patient import Patient
from app.models.user import User, UserRole


def create_admin(db_session: Session) -> User:
    admin = User(
        email="dashboard-admin@example.com",
        full_name="Dashboard Admin",
        password_hash=hash_password("A-strong-password-123"),
        role=UserRole.ADMIN,
        is_active=True,
    )
    db_session.add(admin)
    db_session.commit()
    db_session.refresh(admin)
    return admin


def admin_token(client: TestClient) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "dashboard-admin@example.com",
            "password": "A-strong-password-123",
        },
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def test_dashboard_returns_live_database_counts(
    client: TestClient,
    db_session: Session,
) -> None:
    admin = create_admin(db_session)
    patient_user = User(
        email="dashboard-patient@example.com",
        full_name="Dashboard Patient",
        password_hash=hash_password("A-strong-password-123"),
        role=UserRole.PATIENT,
        is_active=True,
    )
    db_session.add(patient_user)
    db_session.flush()
    db_session.add(Patient(user_id=patient_user.id))
    db_session.commit()

    token = admin_token(client)
    response = client.get(
        "/api/v1/admin/dashboard",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["total_patients"] == 1
    assert response.json()["active_patients"] == 1
    assert response.json()["total_appointments"] == 0
    assert response.json()["today_appointments"] == 0
    assert response.json()["total_doctors"] == 0


def test_dashboard_rejects_patient(
    client: TestClient,
) -> None:
    register = client.post(
        "/api/v1/auth/register",
        json={
            "email": "dashboard-unauthorized@example.com",
            "full_name": "Unauthorized Patient",
            "password": "A-strong-password-123",
        },
    )
    response = client.get(
        "/api/v1/admin/dashboard",
        headers={
            "Authorization": f"Bearer {register.json()['access_token']}",
        },
    )
    assert response.status_code == 403


def test_admin_can_deactivate_and_reactivate_account(
    client: TestClient,
    db_session: Session,
) -> None:
    create_admin(db_session)
    patient_user = User(
        email="account-status@example.com",
        full_name="Account Status Patient",
        password_hash=hash_password("A-strong-password-123"),
        role=UserRole.PATIENT,
        is_active=True,
    )
    db_session.add(patient_user)
    db_session.commit()
    db_session.refresh(patient_user)

    token = admin_token(client)
    headers = {"Authorization": f"Bearer {token}"}
    deactivate = client.patch(
        f"/api/v1/admin/accounts/{patient_user.id}/status",
        headers=headers,
        json={"is_active": False},
    )
    assert deactivate.status_code == 200
    assert deactivate.json()["is_active"] is False

    reactivate = client.patch(
        f"/api/v1/admin/accounts/{patient_user.id}/status",
        headers=headers,
        json={"is_active": True},
    )
    assert reactivate.status_code == 200
    assert reactivate.json()["is_active"] is True
