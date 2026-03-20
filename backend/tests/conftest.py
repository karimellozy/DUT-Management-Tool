"""
tests/conftest.py — Pytest configuration for PostgreSQL-backed tests.

Each test gets a completely clean schema:
  - All tables are dropped and recreated before every test.
  - A FastAPI dependency override routes the app to the TEST_DATABASE_URL
    so the live dut_db is never touched.

Requires the dut_test_db database to already exist.
The Docker Compose postgres/init.sh creates it automatically.
For local runs without Docker, create it manually:
    createdb -U dut_user dut_test_db
"""

import os
import pytest

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

import db_models
from database import get_db
from main import app

# ── Test database URL ─────────────────────────────────────────────────────────
TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql://dut_user:dut_pass@localhost:5432/dut_test_db",
)

test_engine = create_engine(TEST_DATABASE_URL, pool_pre_ping=True)
TestingSessionLocal = sessionmaker(bind=test_engine, autocommit=False, autoflush=False)


def override_get_db():
    """Dependency override — points FastAPI to the test database."""
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


# Apply the override once for the whole test session
app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def clean_db():
    """
    Drop and recreate all tables before every test.
    This guarantees a clean state regardless of test ordering.
    """
    db_models.Base.metadata.drop_all(bind=test_engine)
    db_models.Base.metadata.create_all(bind=test_engine)
    yield
    db_models.Base.metadata.drop_all(bind=test_engine)
