"""
Centralized Role-Based Access Control (RBAC) and Permission Management Service for PostPilot.
Enforces workspace boundaries, system role hierarchies (SUPER_ADMIN, ADMIN, EDITOR, PUBLISHER, ANALYST),
single root authority protection with DB row-locking serialization, self-escalation protection,
sanitized error reporting, and permission-driven access control.
"""
import enum
import hashlib
import logging
import secrets
from datetime import datetime, timedelta
from typing import Dict, Set, Optional, Tuple, Any
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.base import (
    User,
    Organization,
    TeamMember,
    UserRoleEnum,
    Invitation,
)

logger = logging.getLogger(__name__)


def role_to_str(val: Any) -> str:
    """Safely format role enum or string as lowercase string."""
    if hasattr(val, "value"):
        return str(val.value)
    return str(val)


class Permission(str, enum.Enum):
    # Dashboard & Navigation
    DASHBOARD_VIEW = "dashboard.view"
    CALENDAR_VIEW = "calendar.view"

    # Posts & Content
    POSTS_VIEW = "posts.view"
    POSTS_CREATE = "posts.create"
    POSTS_EDIT = "posts.edit"
    POSTS_DELETE = "posts.delete"
    POSTS_PUBLISH = "posts.publish"
    POSTS_SCHEDULE = "posts.schedule"
    POSTS_APPROVE = "posts.approve"

    # Queue
    PUBLISHING_QUEUE_VIEW = "publishing_queue.view"
    PUBLISHING_QUEUE_MANAGE = "publishing_queue.manage"

    # Analytics
    ANALYTICS_VIEW = "analytics.view"
    ANALYTICS_EXPORT = "analytics.export"

    # Social Accounts
    SOCIAL_ACCOUNTS_VIEW = "social_accounts.view"
    SOCIAL_ACCOUNTS_MANAGE = "social_accounts.manage"
    SOCIAL_ACCOUNTS_CONNECT = "social_accounts.connect"
    SOCIAL_ACCOUNTS_DISCONNECT = "social_accounts.disconnect"
    SOCIAL_ACCOUNTS_REMOVE = "social_accounts.remove"

    # Team & Role Governance
    TEAM_VIEW = "team.view"
    TEAM_INVITE_OPERATIONAL = "team.invite_operational"
    TEAM_MANAGE_OPERATIONAL = "team.manage_operational"
    TEAM_INVITE_ADMIN = "team.invite_admin"
    TEAM_MANAGE_ADMIN = "team.manage_admin"

    # Workspace & Settings
    WORKSPACE_VIEW = "workspace.view"
    WORKSPACE_MANAGE = "workspace.manage"
    SETTINGS_VIEW = "settings.view"
    SETTINGS_MANAGE = "settings.manage"

    # Security & Audit
    SECURITY_VIEW = "security.view"
    SECURITY_MANAGE = "security.manage"
    AUDIT_VIEW = "audit.view"


# Role to Permission Matrix Mapping
ROLE_PERMISSIONS: Dict[UserRoleEnum, Set[Permission]] = {
    UserRoleEnum.SUPER_ADMIN: set(Permission),
    UserRoleEnum.ADMIN: {
        Permission.DASHBOARD_VIEW,
        Permission.CALENDAR_VIEW,
        Permission.POSTS_VIEW,
        Permission.POSTS_CREATE,
        Permission.POSTS_EDIT,
        Permission.POSTS_DELETE,
        Permission.POSTS_PUBLISH,
        Permission.POSTS_SCHEDULE,
        Permission.POSTS_APPROVE,
        Permission.PUBLISHING_QUEUE_VIEW,
        Permission.PUBLISHING_QUEUE_MANAGE,
        Permission.ANALYTICS_VIEW,
        Permission.ANALYTICS_EXPORT,
        Permission.SOCIAL_ACCOUNTS_VIEW,
        Permission.SOCIAL_ACCOUNTS_MANAGE,
        Permission.SOCIAL_ACCOUNTS_CONNECT,
        Permission.SOCIAL_ACCOUNTS_DISCONNECT,
        Permission.SOCIAL_ACCOUNTS_REMOVE,
        Permission.TEAM_VIEW,
        Permission.TEAM_INVITE_OPERATIONAL,
        Permission.TEAM_MANAGE_OPERATIONAL,
        Permission.WORKSPACE_VIEW,
        Permission.SETTINGS_VIEW,
    },
    UserRoleEnum.EDITOR: {
        Permission.DASHBOARD_VIEW,
        Permission.CALENDAR_VIEW,
        Permission.POSTS_VIEW,
        Permission.POSTS_CREATE,
        Permission.POSTS_EDIT,
        Permission.PUBLISHING_QUEUE_VIEW,
        Permission.ANALYTICS_VIEW,
        Permission.SOCIAL_ACCOUNTS_VIEW,
    },
    UserRoleEnum.PUBLISHER: {
        Permission.DASHBOARD_VIEW,
        Permission.CALENDAR_VIEW,
        Permission.POSTS_VIEW,
        Permission.POSTS_CREATE,
        Permission.POSTS_EDIT,
        Permission.POSTS_PUBLISH,
        Permission.POSTS_SCHEDULE,
        Permission.POSTS_APPROVE,
        Permission.PUBLISHING_QUEUE_VIEW,
        Permission.PUBLISHING_QUEUE_MANAGE,
        Permission.ANALYTICS_VIEW,
        Permission.SOCIAL_ACCOUNTS_VIEW,
    },
    UserRoleEnum.ANALYST: {
        Permission.DASHBOARD_VIEW,
        Permission.CALENDAR_VIEW,
        Permission.POSTS_VIEW,
        Permission.ANALYTICS_VIEW,
        Permission.ANALYTICS_EXPORT,
        Permission.SOCIAL_ACCOUNTS_VIEW,
    },
}


def normalize_role(role_val: str | UserRoleEnum) -> UserRoleEnum:
    """Normalize string or enum to UserRoleEnum."""
    if isinstance(role_val, UserRoleEnum):
        return role_val
    val = str(role_val).lower().strip()
    try:
        return UserRoleEnum(val)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid role '{role_val}'. Allowed roles: super_admin, admin, editor, publisher, analyst"
        )


def has_permission(role: UserRoleEnum | str, permission: Permission | str) -> bool:
    """Check if role possesses requested Permission."""
    norm_role = normalize_role(role)
    perms = ROLE_PERMISSIONS.get(norm_role, set())
    if isinstance(permission, str):
        try:
            permission = Permission(permission)
        except ValueError:
            return False
    return permission in perms


def can_manage_target_role(actor_role: UserRoleEnum | str, target_role: UserRoleEnum | str) -> bool:
    """Check if actor role has authority to modify or remove target role."""
    norm_actor = normalize_role(actor_role)
    norm_target = normalize_role(target_role)

    if norm_actor == UserRoleEnum.SUPER_ADMIN:
        return norm_target in (UserRoleEnum.ADMIN, UserRoleEnum.EDITOR, UserRoleEnum.PUBLISHER, UserRoleEnum.ANALYST)

    if norm_actor == UserRoleEnum.ADMIN:
        return norm_target in (UserRoleEnum.EDITOR, UserRoleEnum.PUBLISHER, UserRoleEnum.ANALYST)

    return False


def can_invite_role(actor_role: UserRoleEnum | str, target_role: UserRoleEnum | str) -> bool:
    """Check if actor role has authority to invite target role."""
    norm_actor = normalize_role(actor_role)
    norm_target = normalize_role(target_role)

    if norm_actor == UserRoleEnum.SUPER_ADMIN:
        return norm_target in (UserRoleEnum.ADMIN, UserRoleEnum.EDITOR, UserRoleEnum.PUBLISHER, UserRoleEnum.ANALYST)

    if norm_actor == UserRoleEnum.ADMIN:
        return norm_target in (UserRoleEnum.EDITOR, UserRoleEnum.PUBLISHER, UserRoleEnum.ANALYST)

    return False


def get_user_workspace_membership(db: Session, user_id: int, organization_id: Optional[int] = None) -> Optional[TeamMember]:
    """
    Retrieve user's active membership for a given workspace organization.
    If organization_id is None, finds user's active workspace membership.
    """
    query = db.query(TeamMember).filter(
        TeamMember.user_id == user_id,
        TeamMember.status == "active"
    )
    if organization_id is not None:
        query = query.filter(TeamMember.organization_id == organization_id)
    membership = query.first()

    if not membership and organization_id is not None:
        user_rec = db.query(User).filter(User.id == user_id).first()
        is_super = bool(user_rec and (user_rec.is_superuser or str(getattr(user_rec, "role", "")) == "super_admin"))

        org = db.query(Organization).filter(Organization.id == organization_id).first()
        if not org:
            if organization_id == 1:
                org = Organization(id=1, name="Default Workspace", slug="default-workspace")
                db.add(org)
                db.flush()
            else:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace organization not found")

        if is_super:
            membership = TeamMember(
                user_id=user_id,
                organization_id=organization_id,
                role="super_admin",
                status="active"
            )
            db.add(membership)
            db.commit()
            db.refresh(membership)
            return membership

        existing_count = db.query(TeamMember).filter(TeamMember.organization_id == organization_id).count()
        if existing_count == 0:
            role = "editor"

            membership = TeamMember(
                user_id=user_id,
                organization_id=organization_id,
                role=role,
                status="active"
            )
            db.add(membership)
            db.commit()
            db.refresh(membership)
            return membership

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Forbidden: User {user_id} is not a member of workspace {organization_id}"
        )

    return membership


def require_permission(db: Session, user_id: int, organization_id: int, permission: Permission | str) -> TeamMember:
    """Verify user possesses requested permission in workspace; raise 403 HTTP Exception if unauthorized."""
    membership = get_user_workspace_membership(db, user_id, organization_id)
    if not has_permission(membership.role, permission):
        perm_str = role_to_str(permission)
        role_str = role_to_str(membership.role)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Forbidden: Role '{role_str}' lacks permission '{perm_str}'"
        )
    return membership


def create_team_invitation(
    db: Session,
    organization_id: int,
    actor_user_id: int,
    email: str,
    target_role: UserRoleEnum | str
) -> Tuple[Invitation, str]:
    """Create a secure workspace invitation."""
    actor_member = get_user_workspace_membership(db, actor_user_id, organization_id)
    norm_target = normalize_role(target_role)

    if norm_target == UserRoleEnum.SUPER_ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden: Super Admin cannot be created via team invitation."
        )

    if not can_invite_role(actor_member.role, norm_target):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Forbidden: Role '{role_to_str(actor_member.role)}' cannot invite role '{role_to_str(norm_target)}'"
        )

    # Concurrency serialization lock on workspace organization row
    org_query = db.query(Organization).filter(Organization.id == organization_id)
    if db.bind and db.bind.dialect.name == "postgresql":
        org = org_query.with_for_update().first()
    else:
        org = org_query.first()

    if not org:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace organization not found")

    raw_token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    expires_at = datetime.utcnow() + timedelta(days=7)

    invitation = Invitation(
        organization_id=organization_id,
        email=email.strip().lower(),
        role=role_to_str(norm_target),
        token_hash=token_hash,
        invited_by_id=actor_user_id,
        status="pending",
        expires_at=expires_at,
    )
    try:
        db.add(invitation)
        db.commit()
        db.refresh(invitation)
        return invitation, raw_token
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        logger.exception(
            "Team invitation persistence failed for org_id=%s, actor_user_id=%s",
            organization_id, actor_user_id
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An active invitation already exists for this email or request data is invalid."
        )


def update_member_role(
    db: Session,
    organization_id: int,
    actor_user_id: int,
    target_member_id: int,
    new_role: UserRoleEnum | str
) -> TeamMember:
    """Update role of an existing workspace member with DB-level row-lock serialization."""
    actor_member = get_user_workspace_membership(db, actor_user_id, organization_id)
    norm_new_role = normalize_role(new_role)

    # Acquire serialization lock on organization row to prevent TOCTOU race conditions
    org_query = db.query(Organization).filter(Organization.id == organization_id)
    if db.bind and db.bind.dialect.name == "postgresql":
        org = org_query.with_for_update().first()
    else:
        org = org_query.first()

    if not org:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace organization not found")

    target_member = (
        db.query(TeamMember)
        .filter(TeamMember.id == target_member_id, TeamMember.organization_id == organization_id)
        .first()
    )
    if not target_member:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace member not found")

    # Self-escalation protection
    if target_member.user_id == actor_user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden: Cannot modify your own role level"
        )

    target_current_role = normalize_role(target_member.role)

    # Protect Super Admin from modification by non-Super Admin
    if target_current_role == UserRoleEnum.SUPER_ADMIN and normalize_role(actor_member.role) != UserRoleEnum.SUPER_ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden: Super Admin role cannot be modified by other roles."
        )

    # Nobody can promote anyone to Super Admin via role update
    if norm_new_role == UserRoleEnum.SUPER_ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden: Cannot assign Super Admin role."
        )

    # Check actor authority over target's current role and new role
    if not can_manage_target_role(actor_member.role, target_current_role):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Forbidden: Role '{role_to_str(actor_member.role)}' cannot manage target role '{role_to_str(target_current_role)}'"
        )

    if not can_invite_role(actor_member.role, norm_new_role):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Forbidden: Role '{role_to_str(actor_member.role)}' cannot assign role '{role_to_str(norm_new_role)}'"
        )

    try:
        target_member.role = role_to_str(norm_new_role)
        db.commit()
        db.refresh(target_member)
        return target_member
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        logger.exception("Member role update failed for org_id=%s, target_id=%s", organization_id, target_member_id)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Failed to update member role.")


def remove_team_member(
    db: Session,
    organization_id: int,
    actor_user_id: int,
    target_member_id: int
) -> bool:
    """Remove a member from the workspace with serialized DB-level row-lock single Super Admin protection."""
    actor_member = get_user_workspace_membership(db, actor_user_id, organization_id)

    # Acquire serialization lock on organization row to prevent TOCTOU race conditions
    org_query = db.query(Organization).filter(Organization.id == organization_id)
    if db.bind and db.bind.dialect.name == "postgresql":
        org = org_query.with_for_update().first()
    else:
        org = org_query.first()

    if not org:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace organization not found")

    target_member = (
        db.query(TeamMember)
        .filter(TeamMember.id == target_member_id, TeamMember.organization_id == organization_id)
        .first()
    )
    if not target_member:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace member not found")

    target_current_role = normalize_role(target_member.role)

    # Hierarchy protection
    if target_member.user_id != actor_user_id and not can_manage_target_role(actor_member.role, target_current_role):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Forbidden: Role '{role_to_str(actor_member.role)}' cannot remove target role '{role_to_str(target_current_role)}'"
        )

    # Prevent removing sole Super Admin
    if target_current_role == UserRoleEnum.SUPER_ADMIN:
        super_admin_count = (
            db.query(TeamMember)
            .filter(TeamMember.organization_id == organization_id, TeamMember.role == UserRoleEnum.SUPER_ADMIN, TeamMember.status == "active")
            .count()
        )
        if super_admin_count <= 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot remove sole Super Admin. System must retain root authority."
            )

    try:
        db.delete(target_member)
        db.commit()
        return True
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        logger.exception("Member removal failed for org_id=%s, target_id=%s", organization_id, target_member_id)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Failed to remove team member.")
