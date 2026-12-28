from fastapi.testclient import TestClient
import pytest
from fastapi import HTTPException

from app.dependencies.permissions import require_roles
from app.models.user import User, UserRole


def test_patient_registration_and_me(client: TestClient) -> None:
    register_response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "patient@example.com",
            "full_name": "Synthetic Patient",
            "password": "A-strong-password-123",
        },
    )

    assert register_response.status_code == 201
    tokens = register_response.json()

    me_response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )

    assert me_response.status_code == 200
    assert me_response.json()["email"] == "patient@example.com"
    assert me_response.json()["role"] == "patient"


def test_login_rejects_invalid_password(client: TestClient) -> None:
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "login@example.com",
            "full_name": "Login Patient",
            "password": "A-strong-password-123",
        },
    )

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "login@example.com",
            "password": "wrong-password",
        },
    )

    assert response.status_code == 401


def test_refresh_token_logout_revokes_token(client: TestClient) -> None:
    register_response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "refresh@example.com",
            "full_name": "Refresh Patient",
            "password": "A-strong-password-123",
        },
    )
    tokens = register_response.json()

    refresh_response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert refresh_response.status_code == 200

    logout_response = client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert logout_response.status_code == 204

    revoked_response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert revoked_response.status_code == 401


def test_role_permission_dependency_rejects_patient() -> None:
    patient = User(
        email="role@example.com",
        full_name="Role Patient",
        password_hash="unused-test-hash",
        role=UserRole.PATIENT,
        is_active=True,
    )
    admin_dependency = require_roles(UserRole.ADMIN)

    with pytest.raises(HTTPException) as error:
        admin_dependency(patient)

    assert error.value.status_code == 403
