"""Scheduler API — process due scheduled posts."""
import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.services.scheduler_service import process_due_schedules

logger = logging.getLogger(__name__)
router = APIRouter()


class ScheduleIn(BaseModel):
    post_id: int
    scheduled_at: str


@router.post("/schedule")
def schedule_post(payload: ScheduleIn):
    """Legacy stub — prefer POST /api/v1/posts/{id}/schedule."""
    return {"status": "scheduled", "post_id": payload.post_id}


@router.post("/process-due")
async def process_due(limit: int = 20, db: Session = Depends(get_db)):
    """Publish all posts whose scheduled time has arrived."""
    try:
        result = await process_due_schedules(db, limit=max(1, min(limit, 50)))
        return result
    except Exception as e:
        logger.error("process-due failed: %s", e, exc_info=True)
        raise HTTPException(500, f"Failed to process due schedules: {str(e)}")


@router.get("/status")
def scheduler_status(db: Session = Depends(get_db)):
    """How many scheduled posts are waiting / overdue."""
    from datetime import datetime

    from app.models.base import Post, PostStatusEnum, Schedule
    from app.services.scheduler_service import find_due_post_ids

    now = datetime.utcnow()
    waiting = (
        db.query(Post)
        .filter(Post.status == PostStatusEnum.SCHEDULED, Post.scheduled_for > now)
        .count()
    )
    overdue_ids = find_due_post_ids(db, limit=100)
    unsent = (
        db.query(Schedule)
        .filter(Schedule.is_sent == False)  # noqa: E712
        .count()
    )
    return {
        "waiting": waiting,
        "overdue": len(overdue_ids),
        "unsent_schedules": unsent,
        "now_utc": now.isoformat() + "Z",
    }
