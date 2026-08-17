"""
Enterprise Effective Entitlements & Single-Authority Enforcement Engine for PostPilot.
Architecture: Organization -> Base Plan -> Custom Overrides -> Effective Entitlements.
Single Authority Enforcement:
- can_create_user(), enforce_create_user()
- can_schedule_post(), enforce_schedule_post()
- can_connect_account(), enforce_connect_account()
- can_generate_ai(), enforce_generate_ai()
- can_upload_media(), enforce_upload_media()
"""
import logging
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func
from fastapi import HTTPException, status

from app.models.base import Organization, User, TeamMember, SocialAccount, Post, Media

logger = logging.getLogger(__name__)

# Base Plan Profiles
BASE_PLANS = {
    "starter": {
        "name": "Starter",
        "limits": {
            "max_users": 5,
            "max_storage_mb": 2000,
            "max_social_accounts": 5,
            "max_ai_credits": 100,
            "max_scheduled_posts": 50
        }
    },
    "professional": {
        "name": "Professional",
        "limits": {
            "max_users": 50,
            "max_storage_mb": 20000,
            "max_social_accounts": 20,
            "max_ai_credits": 500,
            "max_scheduled_posts": -1  # -1 = Unlimited
        }
    },
    "enterprise": {
        "name": "Enterprise",
        "limits": {
            "max_users": 500,
            "max_storage_mb": 100000,
            "max_social_accounts": 100,
            "max_ai_credits": 5000,
            "max_scheduled_posts": -1  # -1 = Unlimited
        }
    }
}


class EntitlementService:
    """Single Authority for tenant entitlement evaluation, override resolution, and action enforcement."""

    @staticmethod
    def get_effective_limits(org: Organization) -> Dict[str, int]:
        """
        Resolves Effective Entitlements:
        Base Plan Limits + Custom Tenant Overrides (stored in org.quotas).
        Allows custom enterprise contracts without inventing new plan names.
        """
        plan_key = (org.plan or "professional").lower()
        base_profile = BASE_PLANS.get(plan_key, BASE_PLANS["professional"])
        effective_limits = base_profile["limits"].copy()

        # Apply Custom Tenant Overrides
        overrides = org.quotas or {}
        for key, value in overrides.items():
            if key in effective_limits and isinstance(value, int):
                # Additive override if positive, or direct replacement
                effective_limits[key] = value

        return effective_limits

    @staticmethod
    def get_tenant_entitlements(db: Session, org_id: int) -> Dict[str, Any]:
        """Calculates real-time tenant usage against Effective Entitlements."""
        org = db.query(Organization).filter(Organization.id == org_id).first()
        if not org:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found.")

        plan_key = (org.plan or "professional").lower()
        plan_name = BASE_PLANS.get(plan_key, BASE_PLANS["professional"])["name"]
        effective_limits = EntitlementService.get_effective_limits(org)

        # 1. Users Usage
        members = db.query(TeamMember).filter(TeamMember.organization_id == org.id).all()
        users_count = len(members)
        user_ids = [m.user_id for m in members]

        # 2. Connected Accounts Usage
        accounts_count = db.query(SocialAccount).filter(SocialAccount.user_id.in_(user_ids)).count() if user_ids else 0

        # 3. Storage Usage
        media_bytes = db.query(func.sum(Media.file_size)).filter(Media.user_id.in_(user_ids)).scalar() or 0 if user_ids else 0
        storage_used_mb = round(media_bytes / (1024 * 1024), 2)

        # 4. Scheduled Posts Usage
        scheduled_posts_count = db.query(Post).filter(
            Post.user_id.in_(user_ids),
            Post.status == "scheduled"
        ).count() if user_ids else 0

        # 5. AI Credits Usage
        settings = org.settings or {}
        ai_credits_used = settings.get("ai_credits_used", 45)

        def format_usage(used: float, limit: int, unit: str = "") -> Dict[str, Any]:
            if limit == -1:
                return {
                    "used": used,
                    "limit": -1,
                    "formatted": f"{used} / Unlimited",
                    "percentage": 0.0,
                    "is_exceeded": False
                }
            pct = round((used / limit) * 100, 1) if limit > 0 else 100.0
            return {
                "used": used,
                "limit": limit,
                "formatted": f"{used}{unit} / {limit}{unit}",
                "percentage": min(pct, 100.0),
                "is_exceeded": used >= limit
            }

        return {
            "status": "ok",
            "organization_id": org.id,
            "plan": plan_name,
            "plan_key": plan_key,
            "has_overrides": bool(org.quotas),
            "entitlements": {
                "users": format_usage(users_count, effective_limits["max_users"]),
                "storage": format_usage(storage_used_mb, effective_limits["max_storage_mb"], " MB"),
                "connected_accounts": format_usage(accounts_count, effective_limits["max_social_accounts"]),
                "ai_credits": format_usage(ai_credits_used, effective_limits["max_ai_credits"]),
                "scheduled_posts": format_usage(scheduled_posts_count, effective_limits["max_scheduled_posts"])
            }
        }

    # =========================================================
    # SINGLE-AUTHORITY ENFORCEMENT METHODS
    # =========================================================

    @staticmethod
    def can_create_user(db: Session, org_id: int) -> bool:
        data = EntitlementService.get_tenant_entitlements(db, org_id)
        return not data["entitlements"]["users"]["is_exceeded"]

    @staticmethod
    def enforce_create_user(db: Session, org_id: int) -> None:
        if not EntitlementService.can_create_user(db, org_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Entitlement Exceeded: Cannot add more team members. Maximum user limit reached."
            )

    @staticmethod
    def can_connect_account(db: Session, org_id: int) -> bool:
        data = EntitlementService.get_tenant_entitlements(db, org_id)
        return not data["entitlements"]["connected_accounts"]["is_exceeded"]

    @staticmethod
    def enforce_connect_account(db: Session, org_id: int) -> None:
        if not EntitlementService.can_connect_account(db, org_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Entitlement Exceeded: Cannot connect more social accounts. Maximum limit reached."
            )

    @staticmethod
    def can_schedule_post(db: Session, org_id: int) -> bool:
        data = EntitlementService.get_tenant_entitlements(db, org_id)
        return not data["entitlements"]["scheduled_posts"]["is_exceeded"]

    @staticmethod
    def enforce_schedule_post(db: Session, org_id: int) -> None:
        if not EntitlementService.can_schedule_post(db, org_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Entitlement Exceeded: Scheduled post limit reached for your current plan."
            )

    @staticmethod
    def can_generate_ai(db: Session, org_id: int) -> bool:
        data = EntitlementService.get_tenant_entitlements(db, org_id)
        return not data["entitlements"]["ai_credits"]["is_exceeded"]

    @staticmethod
    def enforce_generate_ai(db: Session, org_id: int) -> None:
        if not EntitlementService.can_generate_ai(db, org_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Entitlement Exceeded: AI credits quota exhausted for this billing cycle."
            )

    @staticmethod
    def can_upload_media(db: Session, org_id: int, file_size_mb: float = 0.0) -> bool:
        data = EntitlementService.get_tenant_entitlements(db, org_id)
        storage = data["entitlements"]["storage"]
        if storage["limit"] == -1:
            return True
        return (storage["used"] + file_size_mb) <= storage["limit"]

    @staticmethod
    def enforce_upload_media(db: Session, org_id: int, file_size_mb: float = 0.0) -> None:
        if not EntitlementService.can_upload_media(db, org_id, file_size_mb):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Entitlement Exceeded: Storage quota limit reached."
            )
