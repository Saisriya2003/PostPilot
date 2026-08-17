"""
Team Management & Workspace API endpoints for PostPilot (Phase 7C Refactor).
Replaces invitation workflow with direct team member creation, password reset,
status toggling, role assignment hierarchy, and soft member deletion.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from typing import Optional
from sqlalchemy.orm import Session, joinedload
from datetime import datetime

from app.database.connection import get_db
from app.models.base import TeamMember, User, UserRoleEnum
from app.core import security
from app.services import rbac_service
from app.services.rbac_service import Permission, normalize_role, role_to_str

router = APIRouter()


class CreateTeamMemberRequest(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: str
    role: str = "editor"
    password: Optional[str] = None
    generate_password: bool = True
    user_id: Optional[int] = Field(None, description="Actor user ID (ignored if authenticated)")


class UpdateMemberRoleRequest(BaseModel):
    role: str
    user_id: Optional[int] = Field(None, description="Actor user ID (ignored if authenticated)")


class UpdateMemberStatusRequest(BaseModel):
    is_active: bool
    user_id: Optional[int] = Field(None, description="Actor user ID (ignored if authenticated)")


def _resolve_actor(current_user: Optional[User]) -> int:
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials were not provided."
        )
    return current_user.id


def _resolve_target_org(db: Session, actor_id: int, requested_org_id: int) -> int:
    user = db.query(User).filter(User.id == actor_id).first()
    if user and user.is_superuser:
        return requested_org_id
    m = db.query(TeamMember).filter(
        TeamMember.user_id == actor_id,
        TeamMember.organization_id == requested_org_id,
        TeamMember.status != "removed"
    ).first()
    if m:
        return requested_org_id
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail=f"Forbidden: Access denied to workspace organization {requested_org_id}"
    )


@router.get("/{org_id}/members")
def list_team_members(
    org_id: int,
    current_user: User = Depends(security.get_current_user),
    db: Session = Depends(get_db)
):
    """List workspace team members with status, role, and last login metadata."""
    actor_id = _resolve_actor(current_user)
    org_id = _resolve_target_org(db, actor_id, org_id)
    rbac_service.require_permission(db, actor_id, org_id, Permission.TEAM_VIEW)

    members = (
        db.query(TeamMember)
        .options(joinedload(TeamMember.user))
        .filter(TeamMember.organization_id == org_id, TeamMember.status != "removed")
        .all()
    )

    results = []
    for m in members:
        user_name = (m.user.name if m.user and m.user.name else m.user.email.split("@")[0]) if m.user else f"User {m.user_id}"
        email = m.user.email if m.user else f"user{m.user_id}@example.com"
        is_active = m.user.is_active if m.user else (m.status == "active")
        created_at = m.user.created_at.isoformat() if (m.user and m.user.created_at) else ""
        last_login = m.user.last_login.isoformat() if (m.user and m.user.last_login) else ""
        must_change_password = m.user.must_change_password if m.user else False

        results.append({
            "id": m.id,
            "user_id": m.user_id,
            "organization_id": m.organization_id,
            "name": user_name,
            "email": email,
            "role": role_to_str(m.role),
            "status": m.status if m.status != "active" or is_active else "deactivated",
            "is_active": is_active,
            "created_at": created_at,
            "last_login": last_login,
            "must_change_password": must_change_password,
            "joined_at": m.joined_at.isoformat() if m.joined_at else ""
        })

    return results


@router.post("/{org_id}/members")
def create_team_member(
    payload: CreateTeamMemberRequest,
    org_id: int,
    current_user: User = Depends(security.get_current_user),
    db: Session = Depends(get_db)
):
    """
    Directly create a new workspace team member without invitation tokens.
    Enforces role assignment hierarchy boundaries.
    """
    actor_id = _resolve_actor(current_user)
    target_org_id = _resolve_target_org(db, actor_id, org_id)
    actor_member = rbac_service.get_user_workspace_membership(db, actor_id, target_org_id)

    norm_target_role = normalize_role(payload.role)

    # Super Admin cannot be created via team member creation
    if norm_target_role == UserRoleEnum.SUPER_ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden: Super Admin cannot be created via team creation."
        )

    # Enforce role creation hierarchy
    if not rbac_service.can_invite_role(actor_member.role, norm_target_role):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Forbidden: Role '{role_to_str(actor_member.role)}' cannot create member with role '{role_to_str(norm_target_role)}'"
        )

    clean_email = payload.email.strip().lower()
    existing_user = db.query(User).filter(User.email == clean_email).first()
    if existing_user:
        # Check if already a member of this org
        existing_member = db.query(TeamMember).filter(
            TeamMember.user_id == existing_user.id,
            TeamMember.organization_id == target_org_id,
            TeamMember.status != "removed"
        ).first()
        if existing_member:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User with this email is already a member of this workspace."
            )

    # Generate or hash password
    if payload.password and not payload.generate_password:
        raw_password = payload.password
    else:
        raw_password = security.generate_temporary_password(16)

    hashed_pw = security.hash_password(raw_password)
    full_name = f"{payload.first_name or ''} {payload.last_name or ''}".strip() or clean_email.split("@")[0]

    if not existing_user:
        new_user = User(
            email=clean_email,
            hashed_password=hashed_pw,
            name=full_name,
            is_active=True,
            is_superuser=False,
            must_change_password=True
        )
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        user_id = new_user.id
    else:
        user_id = existing_user.id
        existing_user.must_change_password = True

    new_member = TeamMember(
        user_id=user_id,
        organization_id=target_org_id,
        role=role_to_str(norm_target_role),
        status="active",
        joined_at=datetime.utcnow()
    )
    db.add(new_member)
    db.commit()
    db.refresh(new_member)

    return {
        "success": True,
        "user_id": user_id,
        "member_id": new_member.id,
        "email": clean_email,
        "name": full_name,
        "role": role_to_str(norm_target_role),
        "temporary_password": raw_password,
        "must_change_password": True
    }


@router.post("/{org_id}/members/{member_id}/password/reset")
def reset_member_password(
    member_id: int,
    org_id: int,
    current_user: User = Depends(security.get_current_user),
    db: Session = Depends(get_db)
):
    """Admin endpoint to generate a temporary password for a team member and force password change on next login."""
    actor_id = _resolve_actor(current_user)
    target_org_id = _resolve_target_org(db, actor_id, org_id)
    actor_member = rbac_service.get_user_workspace_membership(db, actor_id, target_org_id)

    target_member = db.query(TeamMember).filter(
        TeamMember.id == member_id,
        TeamMember.organization_id == target_org_id
    ).first()

    if not target_member:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Team member not found.")

    target_user = db.query(User).filter(User.id == target_member.user_id).first()
    if not target_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User account not found.")

    # Hierarchy check
    if not rbac_service.can_manage_target_role(actor_member.role, target_member.role):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Forbidden: Role '{role_to_str(actor_member.role)}' cannot reset password for role '{role_to_str(target_member.role)}'"
        )

    temp_password = security.generate_temporary_password(16)
    target_user.hashed_password = security.hash_password(temp_password)
    target_user.must_change_password = True
    db.commit()

    return {
        "success": True,
        "member_id": member_id,
        "email": target_user.email,
        "temporary_password": temp_password,
        "message": "Temporary password generated successfully."
    }


@router.patch("/{org_id}/members/{member_id}/status")
def update_member_status(
    member_id: int,
    payload: UpdateMemberStatusRequest,
    org_id: int,
    current_user: User = Depends(security.get_current_user),
    db: Session = Depends(get_db)
):
    """Toggle member active / deactivated status."""
    actor_id = _resolve_actor(current_user)
    target_org_id = _resolve_target_org(db, actor_id, org_id)
    actor_member = rbac_service.get_user_workspace_membership(db, actor_id, target_org_id)

    target_member = db.query(TeamMember).filter(
        TeamMember.id == member_id,
        TeamMember.organization_id == target_org_id
    ).first()

    if not target_member:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Team member not found.")

    if not rbac_service.can_manage_target_role(actor_member.role, target_member.role):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Forbidden: Cannot modify status for target role '{role_to_str(target_member.role)}'"
        )

    target_user = db.query(User).filter(User.id == target_member.user_id).first()
    if target_user:
        target_user.is_active = payload.is_active
    target_member.status = "active" if payload.is_active else "deactivated"
    db.commit()

    return {
        "success": True,
        "member_id": member_id,
        "is_active": payload.is_active,
        "status": target_member.status
    }


@router.patch("/{org_id}/members/{member_id}/role")
def update_role(
    member_id: int,
    payload: UpdateMemberRoleRequest,
    org_id: int,
    current_user: User = Depends(security.get_current_user),
    db: Session = Depends(get_db)
):
    """Update role of workspace member."""
    actor_id = _resolve_actor(current_user)
    target_org_id = _resolve_target_org(db, actor_id, org_id)
    updated_member = rbac_service.update_member_role(
        db=db,
        organization_id=target_org_id,
        actor_user_id=actor_id,
        target_member_id=member_id,
        new_role=payload.role
    )
    return {
        "success": True,
        "member_id": updated_member.id,
        "user_id": updated_member.user_id,
        "role": role_to_str(updated_member.role)
    }


@router.delete("/{org_id}/members/{member_id}")
def remove_member(
    member_id: int,
    org_id: int,
    current_user: User = Depends(security.get_current_user),
    db: Session = Depends(get_db)
):
    """Soft remove member from workspace (preserves audit/post referential integrity)."""
    actor_id = _resolve_actor(current_user)
    target_org_id = _resolve_target_org(db, actor_id, org_id)
    actor_member = rbac_service.get_user_workspace_membership(db, actor_id, target_org_id)

    target_member = db.query(TeamMember).filter(
        TeamMember.id == member_id,
        TeamMember.organization_id == target_org_id
    ).first()

    if not target_member:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Team member not found.")

    if target_member.user_id != actor_id and not rbac_service.can_manage_target_role(actor_member.role, target_member.role):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Forbidden: Role '{role_to_str(actor_member.role)}' cannot remove role '{role_to_str(target_member.role)}'"
        )

    # Soft delete
    target_member.status = "removed"
    target_user = db.query(User).filter(User.id == target_member.user_id).first()
    if target_user:
        target_user.is_active = False
    db.commit()

    return {"success": True, "message": "Member removed successfully"}


@router.post("/{org_id}/invitations")
def invite_member_deprecated(
    payload: CreateTeamMemberRequest,
    org_id: int,
    current_user: User = Depends(security.get_current_user),
    db: Session = Depends(get_db)
):
    """Deprecated legacy endpoint redirecting to direct team creation."""
    return create_team_member(payload=payload, org_id=org_id, current_user=current_user, db=db)


@router.get("/{org_id}/permissions")
def get_role_permissions(
    org_id: int,
    current_user: User = Depends(security.get_current_user),
    db: Session = Depends(get_db)
):
    """Get system role definitions and permissions matrix for frontend UI."""
    actor_id = _resolve_actor(current_user)
    target_org_id = _resolve_target_org(db, actor_id, org_id)
    rbac_service.require_permission(db, actor_id, target_org_id, Permission.TEAM_VIEW)
    current_member = rbac_service.get_user_workspace_membership(db, actor_id, target_org_id)

    roles = ["super_admin", "admin", "editor", "publisher", "analyst"]
    matrix = [
        {"feature": "View Dashboard & Calendar", "category": "NAVIGATION", "super_admin": True, "admin": True, "editor": True, "publisher": True, "analyst": True},
        {"feature": "View & Create Posts", "category": "CONTENT", "super_admin": True, "admin": True, "editor": True, "publisher": True, "analyst": False},
        {"feature": "Edit Posts", "category": "CONTENT", "super_admin": True, "admin": True, "editor": True, "publisher": True, "analyst": False},
        {"feature": "Delete Posts", "category": "CONTENT", "super_admin": True, "admin": True, "editor": False, "publisher": False, "analyst": False},
        {"feature": "Publish & Schedule Posts", "category": "PUBLISHING", "super_admin": True, "admin": True, "editor": False, "publisher": True, "analyst": False},
        {"feature": "Approve Posts", "category": "PUBLISHING", "super_admin": True, "admin": True, "editor": False, "publisher": True, "analyst": False},
        {"feature": "Manage Publishing Queue", "category": "PUBLISHING", "super_admin": True, "admin": True, "editor": False, "publisher": True, "analyst": False},
        {"feature": "View Analytics", "category": "ANALYTICS", "super_admin": True, "admin": True, "editor": True, "publisher": True, "analyst": True},
        {"feature": "Export Analytics Reports", "category": "ANALYTICS", "super_admin": True, "admin": True, "editor": False, "publisher": False, "analyst": True},
        {"feature": "Manage Social Accounts", "category": "ACCOUNTS", "super_admin": True, "admin": True, "editor": False, "publisher": False, "analyst": False},
        {"feature": "Create Operational Members (Editor/Pub/Analyst)", "category": "TEAM", "super_admin": True, "admin": True, "editor": False, "publisher": False, "analyst": False},
        {"feature": "Create Admins & Super Admins", "category": "GOVERNANCE", "super_admin": True, "admin": False, "editor": False, "publisher": False, "analyst": False},
        {"feature": "Root Authority Governance", "category": "GOVERNANCE", "super_admin": True, "admin": False, "editor": False, "publisher": False, "analyst": False},
    ]

    return {
        "current_user_role": role_to_str(current_member.role),
        "roles": roles,
        "matrix": matrix
    }

