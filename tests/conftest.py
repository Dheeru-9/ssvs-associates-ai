"""Pytest fixtures providing isolated DB, private storage vault, and authenticated clients."""

import os
from pathlib import Path
import shutil
import tempfile

import pytest
from fastapi.testclient import TestClient

# Configure isolated test environment BEFORE importing app modules
_TEST_DIR = Path(tempfile.mkdtemp(prefix="ssvs_test_"))
os.environ["DATABASE_URL"] = f"sqlite:///{(_TEST_DIR / 'test.db').as_posix()}"
os.environ["STORAGE_LOCAL_VAULT"] = (_TEST_DIR / "vault").as_posix()
os.environ["JWT_SECRET_KEY"] = "test-only-super-secret-key-for-ssvs-ci-0123456789"
os.environ["DEMO_MODE"] = "true"
os.environ["APP_ENV"] = "test"

from backend.app.config import get_settings  # noqa: E402

get_settings.cache_clear()

from backend.app.database import Base, SessionLocal, engine  # noqa: E402
from backend.app.main import app  # noqa: E402
from backend.app.seed import seed_defaults  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def setup_test_environment():
    """Initialize clean schema and seed defaults once for the test session."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_defaults(db)
    finally:
        db.close()
    yield
    engine.dispose()
    shutil.rmtree(_TEST_DIR, ignore_errors=True)


@pytest.fixture()
def client():
    """Return a FastAPI TestClient."""
    with TestClient(app) as tc:
        yield tc


def auth_headers(client: TestClient, email: str, password: str) -> dict:
    """Log in and return Authorization header dict."""
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
