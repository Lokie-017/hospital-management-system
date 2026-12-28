from datetime import date, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.patient import Patient
from app.models.user import User, UserRole


def setup_admin_and_patient(
    db_session: Session,
    client: TestClient,
) -> tuple[User, Patient, str]:
    admin = User(
        email="operational-admin@example.com",
        full_name="Operational Admin",
        password_hash=hash_password("A-strong-password-123"),
        role=UserRole.ADMIN,
        is_active=True,
    )
    patient_user = User(
        email="operational-patient@example.com",
        full_name="Operational Patient",
        password_hash=hash_password("A-strong-password-123"),
        role=UserRole.PATIENT,
        is_active=True,
    )
    db_session.add_all([admin, patient_user])
    db_session.flush()
    patient = Patient(user_id=patient_user.id)
    db_session.add(patient)
    db_session.commit()

    login = client.post(
        "/api/v1/auth/login",
        json={
            "email": "operational-admin@example.com",
            "password": "A-strong-password-123",
        },
    )
    assert login.status_code == 200
    return admin, patient, login.json()["access_token"]


def test_bill_total_and_payment_status(
    client: TestClient,
    db_session: Session,
) -> None:
    _, patient, token = setup_admin_and_patient(db_session, client)
    headers = {"Authorization": f"Bearer {token}"}

    bill_response = client.post(
        "/api/v1/billing/bills",
        headers=headers,
        json={
            "patient_id": str(patient.id),
            "consultation_charges": "500.25",
            "additional_service_charges": "99.75",
        },
    )
    assert bill_response.status_code == 201
    bill = bill_response.json()
    assert bill["total_amount"] == "600.00"

    partial = client.post(
        f"/api/v1/billing/bills/{bill['id']}/payments",
        headers=headers,
        json={
            "amount": "200.00",
            "method": "cash",
            "reference": "synthetic-partial",
        },
    )
    assert partial.status_code == 201
    bills = client.get("/api/v1/billing/bills", headers=headers)
    assert bills.status_code == 200


def test_payment_cannot_exceed_bill_total(
    client: TestClient,
    db_session: Session,
) -> None:
    _, patient, token = setup_admin_and_patient(db_session, client)
    headers = {"Authorization": f"Bearer {token}"}
    bill = client.post(
        "/api/v1/billing/bills",
        headers=headers,
        json={
            "patient_id": str(patient.id),
            "consultation_charges": "100.00",
            "additional_service_charges": "0",
        },
    ).json()

    response = client.post(
        f"/api/v1/billing/bills/{bill['id']}/payments",
        headers=headers,
        json={"amount": "100.01", "method": "cash"},
    )
    assert response.status_code == 422


def test_inventory_purchase_consumption_and_alerts(
    client: TestClient,
    db_session: Session,
) -> None:
    _, _, token = setup_admin_and_patient(db_session, client)
    headers = {"Authorization": f"Bearer {token}"}

    item = client.post(
        "/api/v1/inventory/items",
        headers=headers,
        json={
            "item_name": "Synthetic Gloves",
            "category": "Consumables",
            "quantity": 10,
            "unit": "box",
            "supplier": "Synthetic Supplier",
            "expiry_date": (date.today() - timedelta(days=1)).isoformat(),
            "minimum_stock_level": 5,
        },
    )
    assert item.status_code == 201
    item_id = item.json()["id"]

    purchase = client.post(
        f"/api/v1/inventory/items/{item_id}/movements",
        headers=headers,
        json={
            "quantity_change": 5,
            "transaction_type": "purchase",
            "note": "Synthetic purchase",
        },
    )
    assert purchase.status_code == 200
    assert purchase.json()["quantity"] == 15

    consumption = client.post(
        f"/api/v1/inventory/items/{item_id}/movements",
        headers=headers,
        json={
            "quantity_change": -20,
            "transaction_type": "consumption",
            "note": "Synthetic consumption",
        },
    )
    assert consumption.status_code == 409

    low_stock = client.get(
        "/api/v1/inventory/items",
        headers=headers,
        params={"low_stock_only": "true"},
    )
    assert low_stock.status_code == 200

    expired = client.get(
        "/api/v1/inventory/items",
        headers=headers,
        params={"expired_only": "true"},
    )
    assert expired.status_code == 200
    assert len(expired.json()) == 1
