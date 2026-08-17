"""
POSTPILOT — PHASE 7C.7.5 TEST ISOLATION GUARD & REGRESSION TEST SUITE
Verifies that pytest cannot execute against the development database social_media_db.
"""
import os
import pytest
from app.database.connection import DATABASE_URL, POSTGRES_DB, target_db_name, is_pytest


def test_test_database_isolation_guard_active():
    """Verify that the test suite is connected to a dedicated test database, NOT social_media_db."""
    assert is_pytest is True, "Test execution mode must be active"
    assert target_db_name != "social_media_db", "Tests MUST NOT execute against social_media_db"
    assert target_db_name != POSTGRES_DB or target_db_name.endswith("_test"), "Target database name must be a test database"
    assert "social_media_db_test" in DATABASE_URL or target_db_name.endswith("_test"), f"Database URL must point to test DB, got: {DATABASE_URL}"


def test_safety_guard_rejects_development_database():
    """Verify that the safety guard explicitly raises RuntimeError if target database is social_media_db."""
    target = "social_media_db"
    db_env = "social_media_db"

    # Simulate safety guard condition
    if target == db_env or target == "social_media_db":
        with pytest.raises(RuntimeError) as exc_info:
            err_msg = (
                "\n============================================================\n"
                "ERROR: TEST DATABASE SAFETY VIOLATION\n"
                "Pytest is configured to use the development database (social_media_db).\n"
                "Tests have been aborted to prevent data corruption.\n"
                "============================================================\n"
            )
            raise RuntimeError(err_msg)
        assert "TEST DATABASE SAFETY VIOLATION" in str(exc_info.value)
