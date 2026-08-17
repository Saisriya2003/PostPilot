"""
Workspace Settings & Identity API Router (Phase 7C.4).
Provides /api/v1/workspace/* endpoints protected by require_org_admin.
Super Admins and Org Admins may edit workspace settings; Editors, Publishers, and Analysts receive HTTP 403.
"""
from typing import Dict, Any, Optional, List
from pydantic import BaseModel
from sqlalchemy.orm import Session
from fastapi import APIRouter, Depends, HTTPException, status, Query

from app.database.connection import get_db
from app.models.base import User, TeamMember, UserRoleEnum
from app.core import security
from app.services.workspace_settings_service import WorkspaceSettingsService

router = APIRouter()


def require_org_admin(
    org_id: Optional[int] = Query(None),
    current_user: User = Depends(security.get_current_user),
    db: Session = Depends(get_db)
) -> tuple[User, int]:
    """Enforce Org Admin or Super Admin privileges for workspace configuration."""
    if current_user.is_superuser:
        # Resolve target org_id if omitted
        if not org_id:
            first_membership = db.query(TeamMember).filter(TeamMember.user_id == current_user.id).first()
            target_org_id = first_membership.organization_id if first_membership else 1
        else:
            target_org_id = org_id
        return current_user, target_org_id

    # For regular users, resolve membership
    if not org_id:
        membership = db.query(TeamMember).filter(TeamMember.user_id == current_user.id).first()
        if not membership:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User has no workspace membership.")
        target_org_id = membership.organization_id
    else:
        membership = db.query(TeamMember).filter(
            TeamMember.user_id == current_user.id,
            TeamMember.organization_id == org_id
        ).first()
        if not membership:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied to target organization.")
        target_org_id = org_id

    if membership.role not in (UserRoleEnum.ADMIN, UserRoleEnum.SUPER_ADMIN):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden: Only Organization Admins may modify workspace configuration."
        )

    return current_user, target_org_id


# Pydantic Input Schemas
class GeneralSettingsIn(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    industry: Optional[str] = None
    company_size: Optional[str] = None
    website: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    support_email: Optional[str] = None


class ThemeColorsIn(BaseModel):
    primary: Optional[str] = "#2563EB"
    secondary: Optional[str] = "#0F172A"
    accent: Optional[str] = "#14B8A6"
    success: Optional[str] = "#16A34A"
    warning: Optional[str] = "#F59E0B"
    danger: Optional[str] = "#DC2626"
    background: Optional[str] = "#FFFFFF"
    surface: Optional[str] = "#F8FAFC"
    text: Optional[str] = "#0F172A"


class BrandingIn(BaseModel):
    logo_url: Optional[str] = None
    brand_name: Optional[str] = None
    theme: Optional[str] = "custom"
    colors: Optional[ThemeColorsIn] = None


class LocalizationIn(BaseModel):
    timezone: Optional[str] = "UTC"
    language: Optional[str] = "en"
    currency: Optional[str] = "USD"
    country: Optional[str] = "US"
    date_format: Optional[str] = "YYYY-MM-DD"
    time_format: Optional[str] = "24 Hour"
    week_starts_on: Optional[str] = "Monday"


class PublishingIn(BaseModel):
    default_publish_time: Optional[str] = "09:00"
    auto_schedule: Optional[bool] = True
    default_hashtags: Optional[str] = ""
    default_signature: Optional[str] = ""
    watermark_enabled: Optional[bool] = False


class NotificationsIn(BaseModel):
    publishing_failures: Optional[bool] = True
    publishing_success: Optional[bool] = False
    weekly_reports: Optional[bool] = True
    monthly_reports: Optional[bool] = True
    security_alerts: Optional[bool] = True


class SecuritySettingsIn(BaseModel):
    require_mfa: Optional[bool] = False
    session_timeout_minutes: Optional[int] = 60
    remember_devices: Optional[bool] = True
    max_active_sessions: Optional[int] = 5


class MediaSettingsIn(BaseModel):
    max_upload_size_mb: Optional[int] = 100
    allowed_formats: Optional[List[str]] = ["jpg", "png", "mp4", "mov"]
    image_compression: Optional[bool] = True
    video_optimization: Optional[bool] = True


# Routes
@router.get("/entitlements")
def get_tenant_entitlements(
    auth: tuple[User, int] = Depends(require_org_admin),
    db: Session = Depends(get_db)
):
    current_user, org_id = auth
    from app.services.entitlement_service import EntitlementService
    return EntitlementService.get_tenant_entitlements(db, org_id)


@router.get("/settings")
def get_workspace_settings(
    auth: tuple[User, int] = Depends(require_org_admin),
    db: Session = Depends(get_db)
):
    current_user, org_id = auth
    return WorkspaceSettingsService.get_workspace_settings(db, org_id)


@router.patch("/settings")
def update_general_settings(
    data: GeneralSettingsIn,
    auth: tuple[User, int] = Depends(require_org_admin),
    db: Session = Depends(get_db)
):
    current_user, org_id = auth
    return WorkspaceSettingsService.update_general_settings(db, org_id, current_user.id, data.dict(exclude_unset=True))


@router.patch("/branding")
def update_branding(
    data: BrandingIn,
    auth: tuple[User, int] = Depends(require_org_admin),
    db: Session = Depends(get_db)
):
    current_user, org_id = auth
    return WorkspaceSettingsService.update_branding(db, org_id, current_user.id, data.dict(exclude_unset=True))


@router.patch("/localization")
def update_localization(
    data: LocalizationIn,
    auth: tuple[User, int] = Depends(require_org_admin),
    db: Session = Depends(get_db)
):
    current_user, org_id = auth
    return WorkspaceSettingsService.update_localization(db, org_id, current_user.id, data.dict(exclude_unset=True))


@router.patch("/publishing")
def update_publishing_defaults(
    data: PublishingIn,
    auth: tuple[User, int] = Depends(require_org_admin),
    db: Session = Depends(get_db)
):
    current_user, org_id = auth
    return WorkspaceSettingsService.update_publishing_defaults(db, org_id, current_user.id, data.dict(exclude_unset=True))


@router.patch("/notifications")
def update_notifications(
    data: NotificationsIn,
    auth: tuple[User, int] = Depends(require_org_admin),
    db: Session = Depends(get_db)
):
    current_user, org_id = auth
    return WorkspaceSettingsService.update_notifications(db, org_id, current_user.id, data.dict(exclude_unset=True))


@router.patch("/security")
def update_security_settings(
    data: SecuritySettingsIn,
    auth: tuple[User, int] = Depends(require_org_admin),
    db: Session = Depends(get_db)
):
    current_user, org_id = auth
    return WorkspaceSettingsService.update_security_settings(db, org_id, current_user.id, data.dict(exclude_unset=True))


@router.patch("/media")
def update_media_settings(
    data: MediaSettingsIn,
    auth: tuple[User, int] = Depends(require_org_admin),
    db: Session = Depends(get_db)
):
    current_user, org_id = auth
    return WorkspaceSettingsService.update_media_settings(db, org_id, current_user.id, data.dict(exclude_unset=True))
