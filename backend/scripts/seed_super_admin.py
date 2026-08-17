#!/usr/bin/env python
"""
PostPilot Enterprise Bootstrap System (Phase 7C.1).
Idempotent Platform Root Authority Seeding & Management Script.
Establishes the immutable platform root with exactly ONE Super Admin.
"""
from __future__ import annotations

import argparse
import os
import sys
import secrets
import logging
from pathlib import Path

# Add backend directory to sys.path
_BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

from dotenv import load_dotenv
load_dotenv(dotenv_path=_BACKEND_DIR / ".env", override=True)

from sqlalchemy.orm import Session
from app.database.connection import get_engine, init_session_factory, SessionLocal
from app.models.base import User, TeamMember, Organization, AuditLog, UserRoleEnum
from app.core import security

logger = logging.getLogger("seed_super_admin")

# ANSI Color Codes
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
RESET = "\033[0m"
BOLD = "\033[1m"


def generate_24char_password() -> str:
    """
    Generate a 24-character cryptographically secure random password using Python's secrets module.
    Contains uppercase, lowercase, digits, and special symbols.
    """
    alphabet = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!@#$%^&*()_+-="
    while True:
        password = ''.join(secrets.choice(alphabet) for _ in range(24))
        if (any(c.islower() for c in password)
                and any(c.isupper() for c in password)
                and any(c.isdigit() for c in password)
                and any(c in "!@#$%^&*()_+-=" for c in password)):
            return password


def log_bootstrap_audit(db: Session, user_id: int | None, action: str, details: dict):
    """Create an AuditLog record for bootstrap operations."""
    try:
        log_entry = AuditLog(
            user_id=user_id,
            action=action,
            entity_type="platform_root",
            entity_id=user_id,
            additional_metadata=details,
            ip_address="127.0.0.1"
        )
        db.add(log_entry)
        db.commit()
    except Exception as e:
        db.rollback()
        logger.warning("Failed to record audit log: %s", e)


def get_super_admin_query(db: Session):
    """Query all users assigned the SUPER_ADMIN role or flagged as is_superuser."""
    return db.query(User).filter(
        (User.is_superuser == True) | (User.email == os.getenv("SUPER_ADMIN_EMAIL", "superadmin@postpilot.local"))
    ).all()


def seed_super_admin(db: Session, custom_email: str | None = None, custom_name: str | None = None, create_org: bool = False):
    """
    Default Bootstrap execution:
    Idempotently creates the single Super Admin account if none exists.
    Enforces Root Invariant: COUNT(SUPER_ADMIN) == 1.
    """
    target_email = (custom_email or os.getenv("SUPER_ADMIN_EMAIL") or "superadmin@postpilot.local").strip().lower()
    target_name = (custom_name or os.getenv("SUPER_ADMIN_NAME") or "PostPilot Super Admin").strip()

    super_admins = get_super_admin_query(db)
    count = len(super_admins)

    if count > 1:
        log_bootstrap_audit(db, super_admins[0].id, "SUPER_ADMIN_MULTIPLE_ROOT_VIOLATION", {"count": count})
        print(f"\n{RED}{BOLD}[ERROR] ROOT INVARIANT VIOLATION: Found {count} Super Admin accounts! System must contain exactly 1 Super Admin.{RESET}\n")
        raise RuntimeError(f"ROOT INVARIANT VIOLATION: Found {count} Super Admin accounts! Must contain exactly 1.")

    if count == 1:
        sa = super_admins[0]
        log_bootstrap_audit(db, sa.id, "SUPER_ADMIN_BOOTSTRAP_SKIPPED", {"email": sa.email})
        print(f"\n{YELLOW}============================================")
        print("POSTPILOT PLATFORM BOOTSTRAP")
        print("============================================")
        print(f"[WARNING] Super Admin account already exists ({sa.email}). Skipping bootstrap creation.")
        print(f"============================================{RESET}\n")
        return sa

    # Create root organization only if explicitly requested
    if create_org:
        org = db.query(Organization).filter(Organization.id == 1).first()
        if not org:
            org = Organization(id=1, name="Default Workspace", slug="default-workspace")
            db.add(org)
            db.flush()

    raw_password = generate_24char_password()
    hashed_pw = security.hash_password(raw_password)

    new_sa = User(
        email=target_email,
        name=target_name,
        hashed_password=hashed_pw,
        is_active=True,
        is_superuser=True,
        email_verified=True,
        must_change_password=True
    )
    db.add(new_sa)
    db.flush()

    if create_org:
        org = db.query(Organization).filter(Organization.id == 1).first()
        if org:
            member = TeamMember(
                user_id=new_sa.id,
                organization_id=org.id,
                role="super_admin",
                status="active"
            )
            db.add(member)

    db.commit()
    db.refresh(new_sa)

    log_bootstrap_audit(db, new_sa.id, "SUPER_ADMIN_CREATED", {
        "email": new_sa.email,
        "name": new_sa.name,
        "event": "Platform Super Admin created via bootstrap"
    })

    print(f"\n{GREEN}{BOLD}============================================")
    print("POSTPILOT PLATFORM BOOTSTRAP")
    print("============================================")
    print(f"Super Admin Created: {new_sa.name}")
    print(f"Email:               {new_sa.email}")
    print(f"Temporary Password:  {raw_password}")
    print("Password must be changed on first login.")
    print("Login URL:           http://localhost:5173/login")
    print(f"============================================{RESET}\n")
    return new_sa


def show_super_admin(db: Session):
    """Display Super Admin metadata without revealing passwords."""
    super_admins = get_super_admin_query(db)
    if not super_admins:
        print(f"\n{RED}[ERROR] No Super Admin account exists. Run 'python scripts/seed_super_admin.py' to bootstrap.{RESET}\n")
        return

    sa = super_admins[0]
    log_bootstrap_audit(db, sa.id, "SUPER_ADMIN_SHOW", {"email": sa.email})

    print(f"\n{BOLD}============================================")
    print("POSTPILOT SUPER ADMIN METADATA")
    print("============================================")
    print(f"Name:                 {sa.name}")
    print(f"Email:                {sa.email}")
    print(f"Role:                 SUPER_ADMIN")
    print(f"Status:               {'ACTIVE' if sa.is_active else 'INACTIVE'}")
    print(f"Email Verified:       {sa.email_verified}")
    print(f"Must Change Password: {sa.must_change_password}")
    print(f"Created Date:         {sa.created_at.isoformat() if sa.created_at else 'Unknown'}")
    print(f"Last Login:           {sa.last_login.isoformat() if sa.last_login else 'Never'}")
    print(f"============================================{RESET}\n")


def reset_super_admin(db: Session, force: bool = False):
    """
    Generate a new 24-character temporary password for Super Admin.
    If force=True (Disaster Recovery), unlocks/reactivates the account if disabled.
    """
    super_admins = get_super_admin_query(db)
    if not super_admins:
        print(f"\n{RED}[ERROR] No Super Admin account exists. Run bootstrap first.{RESET}\n")
        return

    sa = super_admins[0]
    if not sa.is_active and not force:
        print(f"\n{RED}[ERROR] Super Admin account is inactive. Use --force-reset for disaster recovery.{RESET}\n")
        return

    new_password = generate_24char_password()
    sa.hashed_password = security.hash_password(new_password)
    sa.must_change_password = True
    if force:
        sa.is_active = True

    db.commit()

    log_bootstrap_audit(db, sa.id, "SUPER_ADMIN_FORCE_RESET" if force else "SUPER_ADMIN_PASSWORD_RESET", {
        "email": sa.email,
        "forced": force
    })

    print(f"\n{GREEN}{BOLD}============================================")
    print(f"POSTPILOT SUPER ADMIN {'FORCE ' if force else ''}PASSWORD RESET")
    print("============================================")
    print(f"Email:              {sa.email}")
    print(f"Temporary Password: {new_password}")
    print(f"Status:             ACTIVE")
    print("Password must be changed on first login.")
    print(f"============================================{RESET}\n")


def verify_super_admin(db: Session) -> bool:
    """Verify that exactly 1 Super Admin account exists and DB consistency is met."""
    super_admins = get_super_admin_query(db)
    count = len(super_admins)

    if count == 1 and super_admins[0].is_active:
        sa = super_admins[0]
        log_bootstrap_audit(db, sa.id, "SUPER_ADMIN_BOOTSTRAP_VERIFY", {"status": "PASS", "email": sa.email})
        print(f"\n{GREEN}{BOLD}[PASS] Root Authority Invariant Verified: Exactly 1 active Super Admin exists ({sa.email}).{RESET}\n")
        return True
    else:
        log_bootstrap_audit(db, 1 if count > 0 else 0, "SUPER_ADMIN_BOOTSTRAP_VERIFY", {"status": "FAIL", "count": count})
        print(f"\n{RED}{BOLD}[FAIL] Root Authority Invariant Violation: Expected 1 Super Admin, found {count}.{RESET}\n")
        return False


def main():
    parser = argparse.ArgumentParser(description="PostPilot Platform Super Admin Bootstrap Utility")
    parser.add_argument("--email", type=str, help="Custom Super Admin email (default: superadmin@postpilot.local or SUPER_ADMIN_EMAIL env)")
    parser.add_argument("--name", type=str, help="Custom Super Admin name (default: PostPilot Super Admin or SUPER_ADMIN_NAME env)")
    parser.add_argument("--show", action="store_true", help="Display Super Admin account metadata (no passwords shown)")
    parser.add_argument("--reset", action="store_true", help="Generate a new 24-char temporary password for active Super Admin")
    parser.add_argument("--force-reset", action="store_true", help="Disaster Recovery: Force password reset & unlock inactive Super Admin")
    parser.add_argument("--verify", action="store_true", help="Verify Root Authority Invariant (COUNT(SUPER_ADMIN) == 1)")

    args = parser.parse_args()

    SessionLocal = init_session_factory()
    db = SessionLocal()

    try:
        if args.show:
            show_super_admin(db)
        elif args.reset:
            reset_super_admin(db, force=False)
        elif args.force_reset:
            reset_super_admin(db, force=True)
        elif args.verify:
            success = verify_super_admin(db)
            if not success:
                sys.exit(1)
        else:
            seed_super_admin(db, custom_email=args.email, custom_name=args.name)
    finally:
        db.close()


if __name__ == "__main__":
    main()
