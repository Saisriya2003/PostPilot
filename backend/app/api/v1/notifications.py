"""Notifications API with strict JWT current_user authentication."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional

from app.database.connection import get_db
from app.models.base import User
from app.core import security
from app.services import notification_service as svc

router = APIRouter()


@router.get("/")
def get_notifications(
    unread_only: bool = False,
    limit: int = Query(50, ge=1, le=100),
    sync: bool = Query(True, description="Backfill from recent posts/accounts"),
    current_user: User = Depends(security.get_current_user),
    db: Session = Depends(get_db),
):
    """Retrieve notifications for the authenticated user."""
    try:
        if sync:
            svc.sync_from_recent_activity(db, current_user.id)
        items = svc.list_notifications(db, current_user.id, unread_only=unread_only, limit=limit)
        return {
            "notifications": [svc.serialize_notification(n) for n in items],
            "unread_count": svc.unread_count(db, current_user.id),
        }
    except Exception as e:
        raise HTTPException(500, f"Failed to list notifications: {e}")


@router.get("/unread-count")
def get_unread_count(
    current_user: User = Depends(security.get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieve unread notification count for authenticated user."""
    try:
        return {"unread_count": svc.unread_count(db, current_user.id)}
    except Exception as e:
        raise HTTPException(500, f"Failed to get unread count: {e}")


@router.post("/{notification_id}/read")
def mark_notification_read(
    notification_id: int,
    current_user: User = Depends(security.get_current_user),
    db: Session = Depends(get_db),
):
    """Mark a specific notification as read."""
    notif = svc.mark_read(db, current_user.id, notification_id)
    if not notif:
        raise HTTPException(404, "Notification not found")
    return svc.serialize_notification(notif)


@router.post("/mark-all-read")
def mark_all_notifications_read(
    current_user: User = Depends(security.get_current_user),
    db: Session = Depends(get_db)
):
    """Mark all notifications as read for current user."""
    updated = svc.mark_all_read(db, current_user.id)
    return {"updated": updated, "unread_count": 0}
