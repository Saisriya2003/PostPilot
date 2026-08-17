"""
POSTPILOT — PHASE 7C.7.4 PLATFORM REGISTRY & SESSION FACTORY TEST SUITE
"""
import pytest
from sqlalchemy import func
from app.database.connection import SessionLocal, init_session_factory
from app.database.init_db import seed_default_platforms
from app.models.base import Platform, PlatformTypeEnum, SocialAccount, User, Organization


def test_session_factory_initialization():
    """Verify session factory initializes cleanly and is callable."""
    assert SessionLocal is not None
    session_factory = init_session_factory()
    assert session_factory is not None
    db = SessionLocal()
    try:
        assert db is not None
    finally:
        db.close()


def test_seed_default_platforms_direct_execution():
    """Verify seed_default_platforms can be executed directly and idempotently."""
    # Seed platforms
    seed_default_platforms()

    db = SessionLocal()
    try:
        platforms = db.query(Platform).all()
        platform_types = {p.platform_type for p in platforms}

        # Verify all 6 required platforms exist
        expected_types = {
            PlatformTypeEnum.FACEBOOK,
            PlatformTypeEnum.INSTAGRAM,
            PlatformTypeEnum.TWITTER,
            PlatformTypeEnum.LINKEDIN,
            PlatformTypeEnum.YOUTUBE,
            PlatformTypeEnum.TIKTOK,
        }

        assert expected_types.issubset(platform_types), f"Missing platform types: {expected_types - platform_types}"

        # Verify all platforms are active
        for p in platforms:
            assert p.is_active is True

        # Verify exactly one row per platform_type (no duplicates)
        counts = db.query(Platform.platform_type, func.count(Platform.id)).group_by(Platform.platform_type).all()
        for p_type, count in counts:
            assert count == 1, f"Duplicate rows detected for platform_type {p_type}: count={count}"

        # Test idempotency (running seed twice produces zero duplicates)
        seed_default_platforms()
        counts_after = db.query(Platform.platform_type, func.count(Platform.id)).group_by(Platform.platform_type).all()
        for p_type, count in counts_after:
            assert count == 1, f"Idempotency violation for platform_type {p_type}: count={count}"

        # Verify YouTube platform lookup resolves by enum, not hardcoded ID
        yt_platform = db.query(Platform).filter(Platform.platform_type == PlatformTypeEnum.YOUTUBE).first()
        assert yt_platform is not None
        assert yt_platform.name == "YouTube"
        assert yt_platform.platform_type == PlatformTypeEnum.YOUTUBE

        fb_platform = db.query(Platform).filter(Platform.platform_type == PlatformTypeEnum.FACEBOOK).first()
        assert fb_platform is not None
        assert fb_platform.name == "Facebook"

    finally:
        db.close()
