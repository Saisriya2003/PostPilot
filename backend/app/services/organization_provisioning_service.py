"""
Enterprise Tenant Provisioning Engine for PostPilot (Phase 7C.3).
Handles atomic, single-transaction organization provisioning with 9 pipeline steps:
1. Validation (Name, Slug, Admin Email, Duplicate Slug/Email checks).
2. Create Organization (Status: PENDING).
3. Initialize Workspace Defaults (Timezone, Language, Currency, Week Starts On, Theme, Formats).
4. Create Organization Admin User (16-char temporary password, must_change_password=True).
5. Assign Team Membership (Role: ADMIN, Status: ACTIVE).
6. Initialize Workspace & Preferences.
7. Initialize Quotas (Users, Storage, Accounts, Posts, API Requests, AI Credits).
8. Audit Trail Recording.
9. Activate Tenant (Status: ACTIVE).
"""
import logging
from datetime import datetime
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.base import Organization, User, TeamMember, AuditLog, UserRoleEnum, SocialAccount, Post
from app.core import security

logger = logging.getLogger(__name__)


class OrganizationProvisioningService:
    """Enterprise Tenant Provisioning Engine with atomic single-transaction rollback protection."""

    @staticmethod
    def provision_tenant(
        db: Session,
        super_admin_id: int,
        name: str,
        slug: str,
        admin_first_name: str,
        admin_last_name: str,
        admin_email: str,
        timezone: Optional[str] = "UTC",
        language: Optional[str] = "en",
        currency: Optional[str] = "USD",
        logo_url: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Executes atomic 9-step tenant provisioning pipeline inside a single database transaction.
        If any step fails, the entire transaction rolls back completely.
        """
        clean_name = name.strip()
        clean_slug = slug.strip().lower()
        clean_email = admin_email.strip().lower()

        # Step 1: Validation
        if not clean_name or not clean_slug or not clean_email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Organization name, slug, and admin email are required."
            )

        if db.query(Organization).filter(Organization.slug == clean_slug).first():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Organization slug '{clean_slug}' is already taken."
            )

        if db.query(User).filter(User.email == clean_email).first():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Admin email '{clean_email}' is already registered."
            )

        # Execute all creation inside atomic savepoint/transaction block
        try:
            # Step 2: Create Organization (Status: PENDING)
            workspace_settings = {
                "timezone": timezone or "UTC",
                "language": language or "en",
                "currency": currency or "USD",
                "week_starts_on": "Monday",
                "theme": "system",
                "date_format": "YYYY-MM-DD",
                "time_format": "24 Hour",
                "default_notifications": {"email_alerts": True, "failed_publish_alert": True},
                "default_publishing": {"auto_shorten_links": True, "require_approval": False}
            }

            quota_limits = {
                "max_users": 10,
                "max_storage_mb": 5000,
                "max_social_accounts": 20,
                "max_scheduled_posts": 500,
                "max_api_requests_per_day": 50000,
                "max_ai_credits": 1000
            }

            org = Organization(
                name=clean_name,
                slug=clean_slug,
                logo_url=logo_url,
                plan="enterprise",
                status="PENDING",
                settings=workspace_settings,
                quotas=quota_limits,
                created_by_id=super_admin_id,
                is_active=True
            )
            db.add(org)
            db.flush()

            # Step 3: Audit Provision Started
            audit_start = AuditLog(
                user_id=super_admin_id,
                action="PLATFORM_TENANT_PROVISION_STARTED",
                entity_type="organization",
                entity_id=org.id,
                additional_metadata={"org_name": org.name, "org_slug": org.slug}
            )
            db.add(audit_start)

            # Step 4: Create Organization Admin User
            temp_password = security.generate_temporary_password(16)
            hashed_pw = security.hash_password(temp_password)

            admin_user = User(
                email=clean_email,
                name=f"{admin_first_name.strip()} {admin_last_name.strip()}",
                hashed_password=hashed_pw,
                is_active=True,
                email_verified=True,
                must_change_password=True
            )
            db.add(admin_user)
            db.flush()

            # Step 5: Assign Team Membership (Role: ADMIN)
            membership = TeamMember(
                user_id=admin_user.id,
                organization_id=org.id,
                role="admin",
                status="active"
            )
            db.add(membership)

            # Step 6 & 7: Audit Creation Steps
            audit_org_created = AuditLog(
                user_id=super_admin_id,
                action="PLATFORM_ORGANIZATION_CREATED",
                entity_type="organization",
                entity_id=org.id,
                additional_metadata={"status": "PENDING", "admin_email": admin_user.email}
            )
            db.add(audit_org_created)

            audit_admin_created = AuditLog(
                user_id=super_admin_id,
                action="PLATFORM_ADMIN_USER_CREATED",
                entity_type="user",
                entity_id=admin_user.id,
                additional_metadata={"role": "admin", "must_change_password": True}
            )
            db.add(audit_admin_created)

            audit_workspace_init = AuditLog(
                user_id=super_admin_id,
                action="PLATFORM_WORKSPACE_PROVISIONED",
                entity_type="organization",
                entity_id=org.id,
                additional_metadata={"settings": workspace_settings, "quotas": quota_limits}
            )
            db.add(audit_workspace_init)

            # Step 8 & 9: Activate Tenant
            org.status = "ACTIVE"
            audit_active = AuditLog(
                user_id=super_admin_id,
                action="PLATFORM_TENANT_ACTIVATED",
                entity_type="organization",
                entity_id=org.id,
                additional_metadata={"status": "ACTIVE"}
            )
            db.add(audit_active)

            db.commit()
            db.refresh(org)
            db.refresh(admin_user)

            # Publish Domain Events
            from app.events.publisher import EventPublisher
            from app.events.base import OrganizationProvisionedEvent, OrganizationActivatedEvent
            EventPublisher.publish(OrganizationProvisionedEvent(
                aggregate_id=str(org.id),
                organization_id=org.id,
                actor_user_id=super_admin_id,
                payload={"org_name": org.name, "admin_email": admin_user.email}
            ), db=db)
            EventPublisher.publish(OrganizationActivatedEvent(
                aggregate_id=str(org.id),
                organization_id=org.id,
                actor_user_id=super_admin_id,
                payload={"status": "ACTIVE"}
            ), db=db)

            logger.info("✅ Tenant '%s' (slug: %s) provisioned successfully with Admin '%s'.", org.name, org.slug, admin_user.email)

            return {
                "status": "ok",
                "message": f"Tenant '{org.name}' provisioned successfully.",
                "organization": {
                    "id": org.id,
                    "name": org.name,
                    "slug": org.slug,
                    "status": org.status,
                    "plan": org.plan,
                    "settings": org.settings,
                    "quotas": org.quotas,
                    "created_at": org.created_at.isoformat() if org.created_at else None
                },
                "admin_user": {
                    "id": admin_user.id,
                    "name": admin_user.name,
                    "email": admin_user.email,
                    "role": "admin"
                },
                "temporary_password": temp_password,
                "must_change_password": True,
                "login_url": "http://localhost:5173/login"
            }

        except Exception as e:
            db.rollback()
            logger.error("❌ Tenant provisioning failed for '%s' (slug: %s). Transaction rolled back: %s", clean_name, clean_slug, e)
            if isinstance(e, HTTPException):
                raise e
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Tenant provisioning failed: {str(e)}"
            )

    @staticmethod
    def get_organization_details(db: Session, org_id: int) -> Dict[str, Any]:
        """Retrieve full organization details, settings, quotas, members, and activity for Organization Details view."""
        org = db.query(Organization).filter(Organization.id == org_id).first()
        if not org:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found.")

        members = db.query(TeamMember).filter(TeamMember.organization_id == org.id).all()
        admin_member = next((m for m in members if m.role in (UserRoleEnum.ADMIN, UserRoleEnum.SUPER_ADMIN)), None)
        admin_user = admin_member.user if (admin_member and admin_member.user) else None

        accounts_count = db.query(SocialAccount).filter(SocialAccount.user_id.in_([m.user_id for m in members])).count() if members else 0
        posts_count = db.query(Post).filter(Post.user_id.in_([m.user_id for m in members])).count() if members else 0

        logs = db.query(AuditLog).filter(
            (AuditLog.entity_type == "organization") & (AuditLog.entity_id == org.id)
        ).order_by(AuditLog.created_at.desc()).limit(10).all()

        return {
            "status": "ok",
            "organization": {
                "id": org.id,
                "name": org.name,
                "slug": org.slug,
                "logo_url": org.logo_url,
                "status": org.status or "ACTIVE",
                "plan": org.plan or "enterprise",
                "created_at": org.created_at.isoformat() if org.created_at else None,
                "created_by": org.created_by.email if org.created_by else "System",
                "settings": org.settings or {},
                "quotas": org.quotas or {},
                "users_count": len(members),
                "connected_accounts_count": accounts_count,
                "posts_count": posts_count,
            },
            "admin": {
                "id": admin_user.id if admin_user else None,
                "name": admin_user.name if admin_user else "N/A",
                "email": admin_user.email if admin_user else "N/A",
                "status": "ACTIVE" if (admin_user and admin_user.is_active) else "INACTIVE"
            },
            "members": [
                {
                    "id": m.user.id if m.user else m.id,
                    "name": m.user.name if m.user else "User",
                    "email": m.user.email if m.user else "N/A",
                    "role": m.role,
                    "status": m.status
                }
                for m in members
            ],
            "recent_activity": [
                {
                    "id": l.id,
                    "timestamp": l.created_at.isoformat() if l.created_at else None,
                    "action": l.action,
                    "details": l.additional_metadata or {}
                }
                for l in logs
            ]
        }
