"""
Pytest configuration and test database isolation fixture.
Enforces that tests operate inside a dedicated isolated test database.
"""
import os
import sys
from pathlib import Path

# Ensure backend root is on sys.path
backend_dir = Path(__file__).resolve().parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

# Flag test execution mode
os.environ["POSTPILOT_TESTING"] = "1"
os.environ["POSTGRES_DB_TEST"] = os.getenv("POSTGRES_DB_TEST", "social_media_db_test")

import pytest
from app.database.connection import get_engine, init_session_factory, SessionLocal, POSTGRES_HOST, POSTGRES_PORT
from app.database.init_db import seed_default_platforms
from app.models.base import Base


@pytest.fixture(scope="session", autouse=True)
def setup_test_database():
    """Session-level fixture: Initializes the isolated test database and seeds system lookup data."""
    test_db = os.getenv("POSTGRES_DB_TEST", "social_media_db_test")
    print(f"\n🧪 TEST DATABASE ACTIVE: postgresql://...@{POSTGRES_HOST}:{POSTGRES_PORT}/{test_db}\n")

    engine = get_engine()
    init_session_factory()

    # Build schema and seed system lookup data in isolated test database
    Base.metadata.create_all(bind=engine)
    seed_default_platforms()

    # Ensure alembic_version table exists in test DB
    from sqlalchemy import text
    with engine.connect() as conn:
        conn.execute(text("CREATE TABLE IF NOT EXISTS alembic_version (version_num VARCHAR(32) NOT NULL, CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num))"))
        res = conn.execute(text("SELECT version_num FROM alembic_version")).fetchone()
        if not res:
            conn.execute(text("INSERT INTO alembic_version (version_num) VALUES ('c7a_repair_userroleenum')"))
        conn.commit()

    yield

    # Clean up engine pool on test completion
    engine.dispose()
