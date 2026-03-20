"""
database.py — SQLAlchemy engine, session factory, and declarative Base.

The DATABASE_URL is read from the environment variable of the same name,
which Docker Compose injects into the backend container.

Default (for local runs without Docker):
    postgresql://dut_user:dut_pass@localhost:5432/dut_db
"""

import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://dut_user:dut_pass@localhost:5432/dut_db",
)

engine = create_engine(DATABASE_URL, pool_pre_ping=True)

SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


class Base(DeclarativeBase):
    pass


def get_db():
    """FastAPI dependency — yields a DB session and closes it after the request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
