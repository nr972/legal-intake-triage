import os

# Set test environment before importing anything else
os.environ["ANTHROPIC_API_KEY"] = ""
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["SEED_ON_STARTUP"] = "false"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from legal_intake.models import Base


@pytest.fixture(autouse=True)
def _patch_database(monkeypatch):
    """Replace the database module's engine and SessionLocal with a test in-memory DB.

    Uses StaticPool so all connections share the same in-memory SQLite database.
    """
    import legal_intake.database as db_module

    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestSession = sessionmaker(bind=test_engine)

    monkeypatch.setattr(db_module, "engine", test_engine)
    monkeypatch.setattr(db_module, "SessionLocal", TestSession)

    Base.metadata.create_all(bind=test_engine)
    yield test_engine
    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()


@pytest.fixture
def db_session(_patch_database) -> Session:
    """Create a database session from the patched test engine."""
    TestSession = sessionmaker(bind=_patch_database)
    session = TestSession()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client(_patch_database) -> TestClient:
    """FastAPI test client using the patched database."""
    from legal_intake.main import app

    with TestClient(app) as c:
        yield c


@pytest.fixture
def seeded_client(client: TestClient, _patch_database) -> TestClient:
    """Test client with sample data pre-seeded."""
    from legal_intake.seed import seed_database

    session = sessionmaker(bind=_patch_database)()
    try:
        seed_database(session)
    finally:
        session.close()
    return client
