"""
Workspace Identity, Branding & Configuration Service Layer (Phase 7C.4).
Decouples tenant settings, branding, theme tokens, localization, publishing, notifications, security, and media configuration.
"""
import logging
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.base import Organization, User, TeamMember, AuditLog, UserRoleEnum

logger = logging.getLogger(__name__)

# Default Theme Tokens
DEFAULT_THEME_TOKENS = {
    "theme": "custom",
    "colors": {
        "primary": "#2563EB",
        "secondary": "#0F172A",
        "accent": "#14B8A6",
        "success": "#16A34A",
        "warning": "#F59E0B",
        "danger": "#DC2626",
        "background": "#FFFFFF",
        "surface": "#F8FAFC",
        "text": "#0F172A"
    }
}


class WorkspaceSettingsService:
    """Core Workspace Settings service providing full identity management."""

    @staticmethod
    def get_workspace_settings(db: Session, org_id: int) -> Dict[str, Any]:
        """Fetch full workspace identity, branding, and configuration settings."""
        org = db.query(Organization).filter(Organization.id == org_id).first()
        if not org:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found.")

        settings = org.settings or {}
        branding = settings.get("branding", {
            "logo_url": org.logo_url,
            "brand_name": org.name,
            "theme": "custom",
            "colors": DEFAULT_THEME_TOKENS["colors"]
        })

        return {
            "status": "ok",
            "organization_id": org.id,
            "name": org.name,
            "slug": org.slug,
            "general": settings.get("general", {
                "industry": "Technology",
                "company_size": "10-50",
                "website": "https://postpilot.app",
                "phone": "+1-800-555-0199",
                "address": "100 Tech Way, San Francisco, CA",
                "support_email": "support@postpilot.app"
            }),
            "branding": branding,
            "localization": settings.get("localization", {
                "timezone": "UTC",
                "language": "en",
                "currency": "USD",
                "country": "US",
                "date_format": "YYYY-MM-DD",
                "time_format": "24 Hour",
                "week_starts_on": "Monday"
            }),
            "publishing": settings.get("publishing", {
                "default_publish_time": "09:00",
                "auto_schedule": True,
                "default_hashtags": "#postpilot #social",
                "default_signature": "-- Sent via PostPilot",
                "watermark_enabled": False
            }),
            "notifications": settings.get("notifications", {
                "publishing_failures": True,
                "publishing_success": False,
                "weekly_reports": True,
                "monthly_reports": True,
                "security_alerts": True
            }),
            "security": settings.get("security", {
                "require_mfa": False,
                "session_timeout_minutes": 60,
                "remember_devices": True,
                "max_active_sessions": 5
            }),
            "media": settings.get("media", {
                "max_upload_size_mb": 100,
                "allowed_formats": ["jpg", "png", "mp4", "mov"],
                "image_compression": True,
                "video_optimization": True
            })
        }

    @staticmethod
    def update_general_settings(db: Session, org_id: int, user_id: int, general_data: Dict[str, Any]) -> Dict[str, Any]:
        """Update workspace general info (name, website, address, support_email)."""
        org = db.query(Organization).filter(Organization.id == org_id).first()
        if not org:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found.")

        settings = dict(org.settings or {})
        settings["general"] = general_data
        org.settings = settings

        if "name" in general_data and general_data["name"].strip():
            org.name = general_data["name"].strip()

        audit = AuditLog(
            user_id=user_id,
            action="WORKSPACE_SETTINGS_UPDATED",
            entity_type="organization",
            entity_id=org.id,
            additional_metadata={"general": general_data}
        )
        db.add(audit)
        db.commit()
        db.refresh(org)
        return {"status": "ok", "message": "General workspace settings updated.", "general": settings["general"]}

    @staticmethod
    def update_branding(db: Session, org_id: int, user_id: int, branding_data: Dict[str, Any]) -> Dict[str, Any]:
        """Update workspace branding & Theme Tokens."""
        org = db.query(Organization).filter(Organization.id == org_id).first()
        if not org:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found.")

        settings = dict(org.settings or {})
        current_branding = settings.get("branding", {})
        current_branding.update(branding_data)

        # Enforce Theme Tokens structure
        if "colors" in branding_data:
            theme_colors = DEFAULT_THEME_TOKENS["colors"].copy()
            theme_colors.update(branding_data["colors"])
            current_branding["colors"] = theme_colors

        settings["branding"] = current_branding
        org.settings = settings
        if "logo_url" in branding_data:
            org.logo_url = branding_data["logo_url"]

        audit = AuditLog(
            user_id=user_id,
            action="WORKSPACE_BRANDING_UPDATED",
            entity_type="organization",
            entity_id=org.id,
            additional_metadata={"branding": current_branding}
        )
        db.add(audit)
        db.commit()
        db.refresh(org)
        return {"status": "ok", "message": "Workspace branding & theme tokens updated.", "branding": current_branding}

    @staticmethod
    def update_localization(db: Session, org_id: int, user_id: int, loc_data: Dict[str, Any]) -> Dict[str, Any]:
        """Update workspace localization (timezone, language, currency, country, formats)."""
        org = db.query(Organization).filter(Organization.id == org_id).first()
        if not org:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found.")

        settings = dict(org.settings or {})
        settings["localization"] = loc_data
        org.settings = settings

        audit = AuditLog(
            user_id=user_id,
            action="WORKSPACE_LOCALIZATION_UPDATED",
            entity_type="organization",
            entity_id=org.id,
            additional_metadata={"localization": loc_data}
        )
        db.add(audit)
        db.commit()
        db.refresh(org)
        return {"status": "ok", "message": "Workspace localization updated.", "localization": loc_data}

    @staticmethod
    def update_publishing_defaults(db: Session, org_id: int, user_id: int, pub_data: Dict[str, Any]) -> Dict[str, Any]:
        """Update default publishing rules, signatures, and hashtags."""
        org = db.query(Organization).filter(Organization.id == org_id).first()
        if not org:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found.")

        settings = dict(org.settings or {})
        settings["publishing"] = pub_data
        org.settings = settings

        audit = AuditLog(
            user_id=user_id,
            action="WORKSPACE_PUBLISHING_DEFAULTS_UPDATED",
            entity_type="organization",
            entity_id=org.id,
            additional_metadata={"publishing": pub_data}
        )
        db.add(audit)
        db.commit()
        db.refresh(org)
        return {"status": "ok", "message": "Publishing defaults updated.", "publishing": pub_data}

    @staticmethod
    def update_notifications(db: Session, org_id: int, user_id: int, notif_data: Dict[str, Any]) -> Dict[str, Any]:
        """Update workspace notification settings."""
        org = db.query(Organization).filter(Organization.id == org_id).first()
        if not org:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found.")

        settings = dict(org.settings or {})
        settings["notifications"] = notif_data
        org.settings = settings

        audit = AuditLog(
            user_id=user_id,
            action="WORKSPACE_NOTIFICATIONS_UPDATED",
            entity_type="organization",
            entity_id=org.id,
            additional_metadata={"notifications": notif_data}
        )
        db.add(audit)
        db.commit()
        db.refresh(org)
        return {"status": "ok", "message": "Notification settings updated.", "notifications": notif_data}

    @staticmethod
    def update_security_settings(db: Session, org_id: int, user_id: int, sec_data: Dict[str, Any]) -> Dict[str, Any]:
        """Update security policies (session timeout, MFA enforcement)."""
        org = db.query(Organization).filter(Organization.id == org_id).first()
        if not org:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found.")

        settings = dict(org.settings or {})
        settings["security"] = sec_data
        org.settings = settings

        audit = AuditLog(
            user_id=user_id,
            action="WORKSPACE_SECURITY_SETTINGS_UPDATED",
            entity_type="organization",
            entity_id=org.id,
            additional_metadata={"security": sec_data}
        )
        db.add(audit)
        db.commit()
        db.refresh(org)
        return {"status": "ok", "message": "Workspace security settings updated.", "security": sec_data}

    @staticmethod
    def update_media_settings(db: Session, org_id: int, user_id: int, media_data: Dict[str, Any]) -> Dict[str, Any]:
        """Update media upload size limits and compression rules."""
        org = db.query(Organization).filter(Organization.id == org_id).first()
        if not org:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found.")

        settings = dict(org.settings or {})
        settings["media"] = media_data
        org.settings = settings

        audit = AuditLog(
            user_id=user_id,
            action="WORKSPACE_MEDIA_SETTINGS_UPDATED",
            entity_type="organization",
            entity_id=org.id,
            additional_metadata={"media": media_data}
        )
        db.add(audit)
        db.commit()
        db.refresh(org)
        return {"status": "ok", "message": "Media settings updated.", "media": media_data}
