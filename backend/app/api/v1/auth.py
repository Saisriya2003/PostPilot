"""
Authentication API — signup, login, current user.
"""
from __future__ import annotations

import logging
import re
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from app.core.security import (
    create_access_token,
    get_user_id_from_token,
    hash_password,
    is_bcrypt_hash,
    verify_password,
    TokenError,
)
from app.database.connection import get_db
from app.models.base import Organization, TeamMember, User, UserRoleEnum

router = APIRouter()
logger = logging.getLogger(__name__)
bearer_scheme = HTTPBearer(auto_error=False)


class SignupIn(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8)
    first_name: str | None = None
    last_name: str | None = None
    name: str | None = None
    organization_name: str | None = None


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class AuthUserOut(BaseModel):
    id: int
    email: str
    name: str | None = None
    first_name: str = ""
    last_name: str = ""
    avatar_url: str | None = None
    job_title: str | None = None
    phone: str | None = None
    language: str | None = "English (US)"


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: AuthUserOut


def _split_name(name: str | None) -> tuple[str, str]:
    if not name or not name.strip():
        return "", ""
    parts = name.strip().split(None, 1)
    if len(parts) == 1:
        return parts[0], ""
    return parts[0], parts[1]


def _user_out(user: User) -> AuthUserOut:
    first, last = _split_name(user.name)
    return AuthUserOut(
        id=user.id,
        email=user.email,
        name=user.name,
        first_name=first,
        last_name=last,
        avatar_url=user.avatar_url,
        job_title=getattr(user, "job_title", None),
        phone=getattr(user, "phone", None),
        language=getattr(user, "language", None) or "English (US)",
    )


def _validate_password(password: str) -> None:
    if len(password) < 8:
        raise HTTPException(status_code=400, detail="Password must be at least 8 characters")
    if not any(c.isdigit() for c in password):
        raise HTTPException(status_code=400, detail="Password must include at least one number")
    if not any(c.isupper() for c in password):
        raise HTTPException(status_code=400, detail="Password must include at least one uppercase letter")


def _validate_gmail(email: str) -> None:
    """Only Gmail addresses may sign up or log in."""
    domain = email.rsplit("@", 1)[-1].lower() if "@" in email else ""
    if domain not in {"gmail.com", "googlemail.com"}:
        raise HTTPException(
            status_code=400,
            detail="Only Gmail addresses (@gmail.com) can sign up or log in",
        )


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "workspace"


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if not credentials or not credentials.credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    try:
        user_id = get_user_id_from_token(credentials.credentials)
    except TokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")

    user = db.query(User).filter(User.id == user_id).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive")
    return user


@router.post("/signup", response_model=AuthResponse)
def signup(data: SignupIn, db: Session = Depends(get_db)):
    email = data.email.lower().strip()
    _validate_gmail(email)
    existing = db.query(User).filter(User.email == email).first()
    if existing:
        raise HTTPException(status_code=400, detail="An account with this email already exists")

    _validate_password(data.password)

    if data.name and data.name.strip():
        full_name = data.name.strip()
    else:
        full_name = f"{(data.first_name or '').strip()} {(data.last_name or '').strip()}".strip() or None

    user = User(
        email=email,
        hashed_password=hash_password(data.password),
        name=full_name,
        is_active=True,
        email_verified=False,
        language="English (US)",
    )
    db.add(user)
    db.flush()

    org_name = (data.organization_name or "").strip()
    if org_name:
        base_slug = _slugify(org_name)
        slug = base_slug
        n = 1
        while db.query(Organization).filter(Organization.slug == slug).first():
            n += 1
            slug = f"{base_slug}-{n}"
        org = Organization(name=org_name, slug=slug, plan="free")
        db.add(org)
        db.flush()
        membership = TeamMember(
            user_id=user.id,
            organization_id=org.id,
            role=UserRoleEnum.ADMIN,
            status="active",
        )
        db.add(membership)

    db.commit()
    db.refresh(user)

    try:
        from app.services import notification_service as notification_service

        notification_service.ensure_notification_enum_values(db)
        notification_service.notify_user_signup(
            db, user.id, name=(user.name or "").split(" ")[0] or None
        )
    except Exception as notif_err:
        logger.warning("Failed to create signup notification: %s", notif_err)

    token = create_access_token(user.id, extra={"email": user.email})
    logger.info("User signed up: %s (id=%s)", user.email, user.id)
    return AuthResponse(access_token=token, user=_user_out(user))


@router.post("/login", response_model=AuthResponse)
def login(data: LoginIn, db: Session = Depends(get_db)):
    email = data.email.lower().strip()
    _validate_gmail(email)
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is disabled")

    # Upgrade legacy plaintext passwords to bcrypt on successful login
    if not is_bcrypt_hash(user.hashed_password):
        user.hashed_password = hash_password(data.password)

    user.last_login = datetime.utcnow()
    db.commit()
    db.refresh(user)

    try:
        from app.services import notification_service as notification_service

        notification_service.ensure_notification_enum_values(db)
        notification_service.notify_user_login(db, user.id)
    except Exception as notif_err:
        logger.warning("Failed to create login notification: %s", notif_err)

    token = create_access_token(user.id, extra={"email": user.email})
    logger.info("User logged in: %s (id=%s)", user.email, user.id)
    return AuthResponse(access_token=token, user=_user_out(user))


@router.get("/me", response_model=AuthUserOut)
def me(current_user: User = Depends(get_current_user)):
    return _user_out(current_user)
