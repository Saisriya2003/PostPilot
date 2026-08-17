#!/usr/bin/env python
"""
PostPilot Development Bootstrap Reset & Golden Database Foundation Script (Phase 7C.7.1).
Resets development database safely to a pristine multi-tenant SaaS baseline.
"""
from __future__ import annotations

import argparse
import os
import sys
import logging
from pathlib import Path

# Add backend directory to sys.path
_BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

from dotenv import load_dotenv
load_dotenv(dotenv_path=_BACKEND_DIR / ".env", override=True)

from sqlalchemy import text
from sqlalchemy.orm import Session
from app.database.connection import get_engine, init_session_factory, SessionLocal
from app.models.base import (
    User, Organization, TeamMember, SocialAccount, Post, Media, Notification,
    Schedule, AuditLog, AuthSession, Invitation, PostPlatform
)
from scripts.seed_super_admin import seed_super_admin, get_super_admin_query

logger = logging.getLogger("reset_development_database")


def verify_development_environment():
    """
    Mandatory safety check: Ensures reset ONLY runs in development environments.
    """
    env = (os.getenv("APP_ENV") or os.getenv("ENVIRONMENT") or os.getenv("POSTPILOT_ENV") or "development").strip().lower()
    if env not in ("development", "dev", "local", "test"):
        print("\nERROR")
        print("Development Bootstrap Reset can only be executed in development environments.")
        print("Database was NOT modified.\n")
        sys.exit(1)


def reset_development_database(preserve_super_admin: bool = False, db: Session | None = None) -> dict:
    """
    Perform controlled database reset within a single database transaction.
    """
    verify_development_environment()

    close_db_at_end = False
    if db is None:
        SessionFactory = init_session_factory()
        db = SessionFactory()
        close_db_at_end = True

    try:
        # Find Super Admin IDs if preserving
        super_admin_ids = []
        if preserve_super_admin:
            super_admins = get_super_admin_query(db)
            super_admin_ids = [sa.id for sa in super_admins]

        # Perform all deletions in one explicit transaction
        try:
            if preserve_super_admin and super_admin_ids:
                # Truncate all business tables cleanly
                db.execute(text("TRUNCATE TABLE post_platforms, schedules, media, posts, social_accounts, notifications, invitations, team_members, organizations, audit_logs, auth_sessions RESTART IDENTITY CASCADE;"))
                if len(super_admin_ids) == 1:
                    db.execute(text("DELETE FROM users WHERE id != :sa_id"), {"sa_id": super_admin_ids[0]})
                else:
                    db.execute(text("DELETE FROM users WHERE id NOT IN :sa_ids"), {"sa_ids": tuple(super_admin_ids)})
            else:
                db.execute(text("TRUNCATE TABLE post_platforms, schedules, media, posts, social_accounts, notifications, invitations, team_members, organizations, audit_logs, auth_sessions, users RESTART IDENTITY CASCADE;"))

            db.commit()
        except Exception as err:
            db.rollback()
            logger.error("Failed to reset database: %s", err)
            raise RuntimeError(f"Database reset transaction aborted: {err}")

        # 4. Bootstrap Super Admin if needed
        super_admin_user = None
        super_admins = get_super_admin_query(db)
        if not super_admins:
            super_admin_user = seed_super_admin(db, create_org=False)
        else:
            super_admin_user = super_admins[0]

        # 5. Post-reset verification & counts
        user_count = db.query(User).count()
        org_count = db.query(Organization).count()
        team_count = db.query(TeamMember).count()
        account_count = db.query(SocialAccount).count()
        post_count = db.query(Post).count()
        media_count = db.query(Media).count()
        notif_count = db.query(Notification).count()
        sched_count = db.query(Schedule).count()
        auth_session_count = db.query(AuthSession).count()
        audit_count = db.query(AuditLog).count()

        # Database Validation & Invariants
        if user_count < 1:
            raise RuntimeError("Root Invariant Violation: Expected at least 1 User after reset.")
        if org_count != 0:
            raise RuntimeError(f"Tenant Isolation Violation: Expected 0 Organizations, found {org_count}.")

        print("\n====================================")
        print("POSTPILOT DEVELOPMENT RESET COMPLETE")
        print("====================================")
        print(f"Super Admin Email:   {super_admin_user.email}")
        print("Login URL:           http://localhost:5173")
        print(f"Users:               {user_count}")
        print(f"Organizations:       {org_count}")
        print(f"Team Members:        {team_count}")
        print(f"Connected Accounts:  {account_count}")
        print(f"Posts:               {post_count}")
        print(f"Media:               {media_count}")
        print(f"Notifications:       {notif_count}")
        print(f"Schedules:           {sched_count}")
        print(f"Auth Sessions:       {auth_session_count}")
        print("Ready to Provision First Tenant.")
        print("====================================\n")

        return {
            "user_count": user_count,
            "org_count": org_count,
            "team_count": team_count,
            "account_count": account_count,
            "post_count": post_count,
            "media_count": media_count,
            "notif_count": notif_count,
            "sched_count": sched_count,
            "auth_session_count": auth_session_count,
            "audit_count": audit_count,
            "super_admin": super_admin_user
        }

    finally:
        if close_db_at_end:
            db.close()


def main():
    parser = argparse.ArgumentParser(description="PostPilot Development Database Reset Utility")
    parser.add_argument(
        "--preserve-super-admin",
        action="store_true",
        help="Preserve existing Super Admin user while deleting all other tenant data"
    )
    args = parser.parse_args()

    reset_development_database(preserve_super_admin=args.preserve_super_admin)


if __name__ == "__main__":
    main()
