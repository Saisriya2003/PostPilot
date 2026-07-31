"""Notifications API."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.services import notification_service as svc

router = APIRouter()


@router.get("/")
def get_notifications(
    user_id: int = Query(1),
    unread_only: bool = False,
    limit: int = Query(50, ge=1, le=100),
    sync: bool = Query(True, description="Backfill from recent posts/accounts"),
    db: Session = Depends(get_db),
):
    try:
        svc.ensure_notification_enum_values(db)
        if sync:
            # Only backfills THIS user's real posts/accounts — never demo/other users
            svc.sync_from_recent_activity(db, user_id)
        items = svc.list_notifications(db, user_id, unread_only=unread_only, limit=limit)
        return {
            "notifications": [svc.serialize_notification(n) for n in items],
            "unread_count": svc.unread_count(db, user_id),
        }
    except Exception as e:
        raise HTTPException(500, f"Failed to list notifications: {e}")


@router.get("/unread-count")
def get_unread_count(user_id: int = Query(1), db: Session = Depends(get_db)):
    try:
        return {"unread_count": svc.unread_count(db, user_id)}
    except Exception as e:
        raise HTTPException(500, f"Failed to get unread count: {e}")


@router.post("/{notification_id}/read")
def mark_notification_read(
    notification_id: int,
    user_id: int = Query(1),
    db: Session = Depends(get_db),
):
    notif = svc.mark_read(db, user_id, notification_id)
    if not notif:
        raise HTTPException(404, "Notification not found")
    return svc.serialize_notification(notif)


@router.post("/mark-all-read")
def mark_all_notifications_read(user_id: int = Query(1), db: Session = Depends(get_db)):
    updated = svc.mark_all_read(db, user_id)
    return {"updated": updated, "unread_count": 0}
