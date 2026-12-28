from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.notification import NotificationType
from app.models.user import User, UserRole


def setup_admin_and_user(db_session: Session) -> tuple[User, User]:
    admin = User(
        email="notification-admin@example.com",
        full_name="Notification Admin",
        password_hash=hash_password("A-strong-password-123"),
        role=UserRole.ADMIN,
        is_active=True,
    )
    recipient = User(
        email="notification-recipient@example.com",
        full_name="Notification Recipient",
        password_hash=hash_password("A-strong-password-123"),
        role=UserRole.PATIENT,
        is_active=True,
    )
    db_session.add_all([admin, recipient])
    db_session.commit()
    db_session.refresh(admin)
    db_session.refresh(recipient)
    return admin, recipient


def login(client: TestClient, email: str) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "A-strong-password-123"},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def test_create_list_and_mark_notification_read(
    client: TestClient,
    db_session: Session,
) -> None:
    _, recipient = setup_admin_and_user(db_session)
    admin_token = login(client, "notification-admin@example.com")
    recipient_token = login(client, "notification-recipient@example.com")

    created = client.post(
        "/api/v1/notifications",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "user_id": str(recipient.id),
            "notification_type": "appointment",
            "title": "Synthetic appointment",
            "message": "Your synthetic appointment has been confirmed.",
        },
    )
    assert created.status_code == 201
    notification = created.json()
    assert notification["is_read"] is False

    unread = client.get(
        "/api/v1/notifications/my",
        headers={"Authorization": f"Bearer {recipient_token}"},
        params={"unread_only": "true"},
    )
    assert unread.status_code == 200
    assert len(unread.json()) == 1

    marked = client.patch(
        f"/api/v1/notifications/{notification['id']}/read",
        headers={"Authorization": f"Bearer {recipient_token}"},
    )
    assert marked.status_code == 200
    assert marked.json()["is_read"] is True
    assert marked.json()["read_at"] is not None


def test_user_cannot_mark_another_users_notification(
    client: TestClient,
    db_session: Session,
) -> None:
    _, recipient = setup_admin_and_user(db_session)
    admin_token = login(client, "notification-admin@example.com")

    created = client.post(
        "/api/v1/notifications",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "user_id": str(recipient.id),
            "notification_type": "system",
            "title": "Private notification",
            "message": "Private synthetic message",
        },
    ).json()

    other = User(
        email="notification-other@example.com",
        full_name="Other Recipient",
        password_hash=hash_password("A-strong-password-123"),
        role=UserRole.PATIENT,
        is_active=True,
    )
    db_session.add(other)
    db_session.commit()
    other_token = login(client, "notification-other@example.com")

    response = client.patch(
        f"/api/v1/notifications/{created['id']}/read",
        headers={"Authorization": f"Bearer {other_token}"},
    )
    assert response.status_code == 403


def test_patient_cannot_create_admin_notification(
    client: TestClient,
    db_session: Session,
) -> None:
    _, recipient = setup_admin_and_user(db_session)
    recipient_token = login(client, "notification-recipient@example.com")

    response = client.post(
        "/api/v1/notifications",
        headers={"Authorization": f"Bearer {recipient_token}"},
        json={
            "user_id": str(recipient.id),
            "notification_type": "billing",
            "title": "Unauthorized",
            "message": "This should not be created",
        },
    )
    assert response.status_code == 403
