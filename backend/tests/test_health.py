from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_root() -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["name"] == "Hospital Management System"


def test_health() -> None:
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_database_health() -> None:
    response = client.get("/api/v1/health/database")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    assert response.json()["dialect"] == "sqlite"

