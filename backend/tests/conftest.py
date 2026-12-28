import os
from collections.abc import Generator

os.environ["DATABASE_URL"] = "sqlite:///./test_hms.db"
os.environ["ENVIRONMENT"] = "test"

import pytest
from sqlalchemy.orm import Session

from app.database.base import Base
from app.database.connection import SessionLocal, engine, get_db
from app.main import app as application
import app.models  # noqa: F401


@pytest.fixture(autouse=True)
def prepare_database() -> Generator[None, None, None]:
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db_session() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def client(db_session: Session):
    def override_get_db() -> Generator[Session, None, None]:
        yield db_session

    application.dependency_overrides[get_db] = override_get_db
    from fastapi.testclient import TestClient

    with TestClient(application) as test_client:
        yield test_client
    application.dependency_overrides.clear()
