"""
User profile API — get, update, and avatar upload.
"""
from __future__ import annotations

import logging
import uuid
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.base import User

router = APIRouter()
logger = logging.getLogger(__name__)

ALLOWED_AVATAR_TYPES = {"image/jpeg", "image/jpg", "image/png", "image/webp"}
MAX_AVATAR_BYTES = 2 * 1024 * 1024  # 2 MB


class ProfileOut(BaseModel):
    id: int
    email: str
    first_name: str = ""
    last_name: str = ""
    name: Optional[str] = None
    job_title: Optional[str] = None
    phone: Optional[str] = None
    language: Optional[str] = "English (US)"
    avatar_url: Optional[str] = None


class ProfileUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[EmailStr] = None
    job_title: Optional[str] = None
    phone: Optional[str] = Field(default=None, max_length=50)
    language: Optional[str] = None
    avatar_url: Optional[str] = None


def ensure_user_profile_columns(db: Session) -> None:
    """Add profile columns to existing users tables (create_all does not alter)."""
    statements = [
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS job_title VARCHAR(255)",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS phone VARCHAR(50)",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS language VARCHAR(50) DEFAULT 'English (US)'",
    ]
    for stmt in statements:
        try:
            db.execute(text(stmt))
            db.commit()
        except Exception as e:
            db.rollback()
            logger.debug("Column ensure skipped/failed: %s (%s)", stmt, e)


def _split_name(name: Optional[str]) -> tuple[str, str]:
    if not name or not name.strip():
        return "", ""
    parts = name.strip().split(None, 1)
    if len(parts) == 1:
        return parts[0], ""
    return parts[0], parts[1]


def _profile_from_user(user: User) -> ProfileOut:
    first_name, last_name = _split_name(user.name)
    return ProfileOut(
        id=user.id,
        email=user.email,
        first_name=first_name,
        last_name=last_name,
        name=user.name,
        job_title=getattr(user, "job_title", None),
        phone=getattr(user, "phone", None),
        language=getattr(user, "language", None) or "English (US)",
        avatar_url=user.avatar_url,
    )


def _get_or_create_user(db: Session, user_id: int) -> User:
    ensure_user_profile_columns(db)
    user = db.query(User).filter(User.id == user_id).first()
    if user:
        return user

    # Fall back to first user (app currently hardcodes user_id=1)
    user = db.query(User).order_by(User.id.asc()).first()
    if user:
        return user

    user = User(
        email="admin@example.com",
        hashed_password="password",
        name="Sarah Chen",
        job_title="Head of Marketing",
        language="English (US)",
        is_active=True,
        is_superuser=True,
        email_verified=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.get("/", response_model=list[ProfileOut])
def list_users(db: Session = Depends(get_db)):
    ensure_user_profile_columns(db)
    users = db.query(User).order_by(User.id.asc()).limit(50).all()
    return [_profile_from_user(u) for u in users]


@router.get("/{user_id}/profile", response_model=ProfileOut)
def get_profile(user_id: int, db: Session = Depends(get_db)):
    user = _get_or_create_user(db, user_id)
    return _profile_from_user(user)


@router.patch("/{user_id}/profile", response_model=ProfileOut)
def update_profile(user_id: int, payload: ProfileUpdate, db: Session = Depends(get_db)):
    user = _get_or_create_user(db, user_id)

    if payload.first_name is not None or payload.last_name is not None:
        first = payload.first_name if payload.first_name is not None else _split_name(user.name)[0]
        last = payload.last_name if payload.last_name is not None else _split_name(user.name)[1]
        user.name = f"{first} {last}".strip() or user.name

    if payload.email is not None:
        existing = (
            db.query(User)
            .filter(User.email == payload.email, User.id != user.id)
            .first()
        )
        if existing:
            raise HTTPException(status_code=400, detail="Email is already in use")
        user.email = payload.email

    if payload.job_title is not None:
        user.job_title = payload.job_title
    if payload.phone is not None:
        user.phone = payload.phone
    if payload.language is not None:
        user.language = payload.language
    if payload.avatar_url is not None:
        user.avatar_url = payload.avatar_url

    db.commit()
    db.refresh(user)
    return _profile_from_user(user)


@router.post("/{user_id}/avatar", response_model=ProfileOut)
async def upload_avatar(
    user_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    user = _get_or_create_user(db, user_id)

    content_type = (file.content_type or "").lower()
    if content_type not in ALLOWED_AVATAR_TYPES:
        raise HTTPException(status_code=400, detail="Only JPG, PNG, or WebP images are allowed")

    data = await file.read()
    if len(data) > MAX_AVATAR_BYTES:
        raise HTTPException(status_code=400, detail="Image must be 2 MB or smaller")

    upload_dir = Path("uploads/avatars")
    upload_dir.mkdir(parents=True, exist_ok=True)

    ext = Path(file.filename or "").suffix.lower()
    if ext not in {".jpg", ".jpeg", ".png", ".webp"}:
        ext = ".jpg" if "jpeg" in content_type or "jpg" in content_type else ".png"

    unique_name = f"user_{user.id}_{uuid.uuid4().hex}{ext}"
    file_path = upload_dir / unique_name
    with open(file_path, "wb") as buffer:
        buffer.write(data)

    # Local URL so the frontend can display the image without relying on the public tunnel
    avatar_url = f"http://127.0.0.1:8000/uploads/avatars/{unique_name}"
    user.avatar_url = avatar_url
    db.commit()
    db.refresh(user)
    logger.info("Avatar uploaded for user %s -> %s", user.id, avatar_url)
    return _profile_from_user(user)


@router.get("/{user_id}", response_model=ProfileOut)
def get_user(user_id: int, db: Session = Depends(get_db)):
    user = _get_or_create_user(db, user_id)
    return _profile_from_user(user)
