"""
Authentication & Session API endpoints for PostPilot (Phase 7B.1).
Handles login, signup, atomic opaque token refresh with FOR UPDATE row locking, family replay revocation,
logout (current and all devices), and authenticated user profile (/me).
"""
import uuid
import logging
from datetime import datetime, timedelta
from typing import Optional
from pydantic import BaseModel
from sqlalchemy.orm import Session
from fastapi import APIRouter, Depends, HTTPException, status, Request

from app.database.connection import get_db
from app.models.base import User, TeamMember, AuthSession
from app.core import security
from app.services import rbac_service

logger = logging.getLogger(__name__)

router = APIRouter()


class SignupIn(BaseModel):
    email: str
    password: str
    name: Optional[str] = None


class LoginIn(BaseModel):
    email: str
    password: str


class RefreshIn(BaseModel):
    refresh_token: str


class LogoutIn(BaseModel):
    refresh_token: Optional[str] = None
    all_devices: Optional[bool] = False


@router.post("/signup")
def signup(data: SignupIn, request: Request, db: Session = Depends(get_db)):
    """Register a new user account and establish a new AuthSession family."""
    existing = db.query(User).filter(User.email == data.email.strip().lower()).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with this email already exists."
        )

    user = User(
        email=data.email.strip().lower(),
        hashed_password=security.hash_password(data.password),
        name=data.name or data.email.split("@")[0],
        is_active=True,
        is_superuser=False
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    # Issue access JWT and new AuthSession opaque refresh token
    access_token = security.create_access_token(user.id)
    raw_refresh_token = security.generate_opaque_refresh_token()
    token_hash = security.hmac_hash_refresh_token(raw_refresh_token)
    session_family_id = str(uuid.uuid4())
    expires_at = datetime.utcnow() + timedelta(days=security.REFRESH_TOKEN_EXPIRE_DAYS)

    session = AuthSession(
        user_id=user.id,
        refresh_token_hash=token_hash,
        session_family_id=session_family_id,
        parent_session_id=None,
        expires_at=expires_at,
        created_at=datetime.utcnow(),
        last_used_at=datetime.utcnow(),
        user_agent=request.headers.get("user-agent"),
        ip_address=request.client.host if request.client else None
    )
    db.add(session)
    db.commit()

    return {
        "status": "ok",
        "user_id": user.id,
        "email": user.email,
        "access_token": access_token,
        "refresh_token": raw_refresh_token,
        "token_type": "bearer"
    }


@router.post("/login")
def login(data: LoginIn, request: Request, db: Session = Depends(get_db)):
    """Authenticate user credentials, lazy migrate password if needed, and issue access/opaque refresh tokens."""
    user = db.query(User).filter(User.email == data.email.strip().lower()).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password."
        )

    is_valid, needs_rehash = security.verify_password_and_needs_rehash(data.password, user.hashed_password)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password."
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is deactivated."
        )

    # Zero-downtime lazy password migration commit
    if needs_rehash:
        user.hashed_password = security.hash_password(data.password)
        db.commit()
        db.refresh(user)

    access_token = security.create_access_token(user.id)
    raw_refresh_token = security.generate_opaque_refresh_token()
    token_hash = security.hmac_hash_refresh_token(raw_refresh_token)
    session_family_id = str(uuid.uuid4())
    expires_at = datetime.utcnow() + timedelta(days=security.REFRESH_TOKEN_EXPIRE_DAYS)

    session = AuthSession(
        user_id=user.id,
        refresh_token_hash=token_hash,
        session_family_id=session_family_id,
        parent_session_id=None,
        expires_at=expires_at,
        created_at=datetime.utcnow(),
        last_used_at=datetime.utcnow(),
        user_agent=request.headers.get("user-agent"),
        ip_address=request.client.host if request.client else None
    )
    db.add(session)
    db.commit()

    # Get active organization membership role
    if user.is_superuser or (hasattr(user, "role") and str(user.role) == "super_admin"):
        role_str = "super_admin"
    else:
        membership = rbac_service.get_user_workspace_membership(db, user.id)
        if membership:
            role_str = membership.role.value if hasattr(membership.role, "value") else str(membership.role)
        else:
            role_str = "member"

    return {
        "status": "ok",
        "user_id": user.id,
        "email": user.email,
        "name": user.name,
        "role": role_str,
        "must_change_password": user.must_change_password,
        "access_token": access_token,
        "refresh_token": raw_refresh_token,
        "token_type": "bearer"
    }


class ChangePasswordIn(BaseModel):
    current_password: str
    new_password: str


@router.post("/change-password")
def change_password(
    data: ChangePasswordIn,
    current_user: User = Depends(security.get_current_user),
    db: Session = Depends(get_db)
):
    """Allow authenticated user (or user flagged with must_change_password=True) to change password."""
    if not security.verify_password(data.current_password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect."
        )

    current_user.hashed_password = security.hash_password(data.new_password)
    current_user.must_change_password = False
    db.commit()
    db.refresh(current_user)

    return {"status": "ok", "message": "Password changed successfully"}


@router.get("/me")
def get_current_user_profile(
    current_user: User = Depends(security.get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieve profile and workspace effective role for current authenticated user."""
    if current_user.is_superuser or (hasattr(current_user, "role") and str(current_user.role) == "super_admin"):
        return {
            "id": current_user.id,
            "email": current_user.email,
            "name": current_user.name,
            "organization_id": None,
            "role": "super_admin",
            "permissions": ["*"],
            "must_change_password": current_user.must_change_password
        }

    membership = rbac_service.get_user_workspace_membership(db, current_user.id)
    if not membership:
        return {
            "id": current_user.id,
            "email": current_user.email,
            "name": current_user.name,
            "organization_id": None,
            "role": "member",
            "permissions": [],
            "must_change_password": current_user.must_change_password
        }

    role_str = membership.role.value if hasattr(membership.role, "value") else str(membership.role)
    perms = [p.value for p in rbac_service.ROLE_PERMISSIONS.get(membership.role, set())]

    return {
        "id": current_user.id,
        "email": current_user.email,
        "name": current_user.name,
        "organization_id": membership.organization_id,
        "role": role_str,
        "permissions": perms,
        "must_change_password": current_user.must_change_password
    }


@router.post("/refresh")
def refresh(data: RefreshIn, request: Request, db: Session = Depends(get_db)):
    """
    Exchange valid opaque refresh token for new access/refresh tokens.
    Uses atomic FOR UPDATE row locking and enforces Gold Standard family-wide replay revocation.
    """
    raw_token = data.refresh_token.strip()
    token_hash = security.hmac_hash_refresh_token(raw_token)

    # Atomic row-locking query
    session_query = db.query(AuthSession).filter(AuthSession.refresh_token_hash == token_hash)
    if db.bind and db.bind.dialect.name == "postgresql":
        session = session_query.with_for_update().first()
    else:
        session = session_query.first()

    # If session unknown or expired -> reject
    if not session:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication refresh token."
        )

    # GOLD STANDARD REPLAY DETECTION: If session is already revoked, revoke ENTIRE family!
    if session.revoked_at is not None:
        logger.warning(
            "[SECURITY ALERT] Refresh token replay detected! Revoking family_id=%s for user_id=%s (session_id=%s)",
            session.session_family_id, session.user_id, session.id
        )
        now = datetime.utcnow()
        db.query(AuthSession).filter(
            AuthSession.session_family_id == session.session_family_id,
            AuthSession.revoked_at.is_(None)
        ).update({
            "revoked_at": now,
            "revoked_reason": f"family_revoked_due_to_replay_attack_session_{session.id}"
        }, synchronize_session=False)
        db.commit()

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Security violation: Refresh token has already been used and session family was revoked."
        )

    # Check session expiration
    if session.expires_at < datetime.utcnow():
        session.revoked_at = datetime.utcnow()
        session.revoked_reason = "expired"
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has expired."
        )

    # Verify user active
    user = db.query(User).filter(User.id == session.user_id, User.is_active == True).first()
    if not user:
        session.revoked_at = datetime.utcnow()
        session.revoked_reason = "user_inactive"
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User no longer active or found."
        )

    # Mark current session as rotated
    now = datetime.utcnow()
    session.revoked_at = now
    session.revoked_reason = "rotated"
    session.last_used_at = now

    # Issue rotated opaque token in the SAME session family with parent lineage tracking
    new_raw_refresh_token = security.generate_opaque_refresh_token()
    new_token_hash = security.hmac_hash_refresh_token(new_raw_refresh_token)
    new_expires_at = now + timedelta(days=security.REFRESH_TOKEN_EXPIRE_DAYS)

    new_session = AuthSession(
        user_id=user.id,
        refresh_token_hash=new_token_hash,
        session_family_id=session.session_family_id,
        parent_session_id=session.id,
        expires_at=new_expires_at,
        created_at=now,
        last_used_at=now,
        user_agent=request.headers.get("user-agent"),
        ip_address=request.client.host if request.client else None
    )
    db.add(new_session)
    db.commit()

    new_access_token = security.create_access_token(user.id)

    return {
        "status": "ok",
        "access_token": new_access_token,
        "refresh_token": new_raw_refresh_token,
        "token_type": "bearer"
    }


@router.post("/logout")
def logout(
    data: Optional[LogoutIn] = None,
    current_user: User = Depends(security.get_current_user),
    db: Session = Depends(get_db)
):
    """
    Logout authenticated user session server-side.
    Supports single device session revocation or all devices family revocation.
    """
    now = datetime.utcnow()
    all_devices = data.all_devices if data else False

    if all_devices:
        db.query(AuthSession).filter(
            AuthSession.user_id == current_user.id,
            AuthSession.revoked_at.is_(None)
        ).update({
            "revoked_at": now,
            "revoked_reason": "user_logout_all_devices"
        }, synchronize_session=False)
        db.commit()
        return {"status": "ok", "message": "Successfully logged out from all devices"}

    if data and data.refresh_token:
        token_hash = security.hmac_hash_refresh_token(data.refresh_token.strip())
        session = db.query(AuthSession).filter(
            AuthSession.refresh_token_hash == token_hash,
            AuthSession.user_id == current_user.id
        ).first()
        if session and session.revoked_at is None:
            session.revoked_at = now
            session.revoked_reason = "user_logout"
            db.commit()

    return {"status": "ok", "message": "Successfully logged out"}


@router.get("/me")
def get_current_user_profile(
    current_user: User = Depends(security.get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieve profile and tenant workspace effective role for current authenticated user."""
    if current_user.is_superuser or (hasattr(current_user, "role") and str(current_user.role) == "super_admin"):
        return {
            "id": current_user.id,
            "email": current_user.email,
            "name": current_user.name,
            "organization_id": None,
            "role": "super_admin",
            "permissions": ["*"],
            "must_change_password": current_user.must_change_password
        }

    membership = db.query(TeamMember).filter(
        TeamMember.user_id == current_user.id,
        TeamMember.status == "active"
    ).first()

    if not membership:
        return {
            "id": current_user.id,
            "email": current_user.email,
            "name": current_user.name,
            "organization_id": None,
            "role": "member",
            "permissions": [],
            "must_change_password": current_user.must_change_password
        }

    role_str = membership.role.value if hasattr(membership.role, "value") else str(membership.role)
    perms = [p.value for p in rbac_service.ROLE_PERMISSIONS.get(membership.role, set())]

    return {
        "id": current_user.id,
        "email": current_user.email,
        "name": current_user.name,
        "organization_id": membership.organization_id,
        "role": role_str,
        "permissions": perms,
        "must_change_password": current_user.must_change_password
    }
