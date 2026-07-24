"""Background processing for scheduled posts."""
from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session, joinedload

from app.models.base import Post, PostPlatform, PostStatusEnum, Schedule
from app.services.publishing_service import PublishingService

logger = logging.getLogger(__name__)


def _naive_utc_now() -> datetime:
    return datetime.utcnow()


def find_due_post_ids(db: Session, limit: int = 20) -> List[int]:
    """Return post IDs that are due for publishing."""
    now = _naive_utc_now()
    due_ids: List[int] = []

    # Prefer explicit Schedule rows that have not been sent
    schedules = (
        db.query(Schedule)
        .filter(Schedule.is_sent == False, Schedule.scheduled_at <= now)  # noqa: E712
        .order_by(Schedule.scheduled_at.asc())
        .limit(limit)
        .all()
    )
    for schedule in schedules:
        if schedule.post_id not in due_ids:
            due_ids.append(schedule.post_id)

    # Also catch posts marked scheduled whose scheduled_for has passed
    # (covers rows without a Schedule record)
    remaining = max(0, limit - len(due_ids))
    if remaining:
        posts = (
            db.query(Post)
            .filter(
                Post.status == PostStatusEnum.SCHEDULED,
                Post.scheduled_for.isnot(None),
                Post.scheduled_for <= now,
            )
            .order_by(Post.scheduled_for.asc())
            .limit(remaining)
            .all()
        )
        for post in posts:
            if post.id not in due_ids:
                due_ids.append(post.id)

    return due_ids


async def publish_due_post(db: Session, post_id: int) -> Dict[str, Any]:
    """Publish a single due scheduled post and mark its schedules sent."""
    post = (
        db.query(Post)
        .options(joinedload(Post.post_platforms).joinedload(PostPlatform.platform))
        .filter(Post.id == post_id)
        .first()
    )
    if not post:
        return {"post_id": post_id, "status": "skipped", "reason": "not_found"}

    if post.status not in (PostStatusEnum.SCHEDULED, PostStatusEnum.DRAFT):
        # Already handled
        _mark_schedules_sent(db, post_id, error=None)
        return {"post_id": post_id, "status": "skipped", "reason": f"status={post.status.value}"}

    platform_ids = [pp.platform_id for pp in (post.post_platforms or [])]
    # Fallback: metadata platform keys are names, not IDs — publishing service
    # can publish to all connected accounts when platform_ids is empty/None.
    ids_arg: Optional[List[int]] = platform_ids or None

    logger.info(
        "Publishing due scheduled post %s (platforms=%s)",
        post_id,
        ids_arg,
    )

    try:
        service = PublishingService(db)
        result = await service.publish_post(post_id=post_id, platform_ids=ids_arg)
        _mark_schedules_sent(db, post_id, error=None)
        db.commit()
        try:
            from app.services import notification_service as notification_service

            refreshed = db.query(Post).filter(Post.id == post_id).first()
            if refreshed:
                notification_service.notify_post_publish_result(
                    db,
                    refreshed,
                    overall_status=result.get("overall_status", "failed"),
                    platforms=result.get("platforms") or [],
                )
        except Exception as notif_err:  # noqa: BLE001
            logger.warning("Failed to create scheduled-publish notification: %s", notif_err)
        return {
            "post_id": post_id,
            "status": result.get("overall_status", "published"),
            "platforms": result.get("platforms", []),
        }
    except Exception as exc:  # noqa: BLE001
        logger.error("Failed to publish scheduled post %s: %s", post_id, exc, exc_info=True)
        try:
            post.status = PostStatusEnum.FAILED
            _mark_schedules_sent(db, post_id, error=str(exc))
            db.commit()
        except Exception:  # noqa: BLE001
            db.rollback()
        return {"post_id": post_id, "status": "failed", "error": str(exc)}


def _mark_schedules_sent(db: Session, post_id: int, error: Optional[str]) -> None:
    now = _naive_utc_now()
    schedules = (
        db.query(Schedule)
        .filter(Schedule.post_id == post_id, Schedule.is_sent == False)  # noqa: E712
        .all()
    )
    for schedule in schedules:
        schedule.is_sent = True
        schedule.sent_at = now
        if error:
            schedule.error_message = error
            schedule.retry_count = (schedule.retry_count or 0) + 1


async def process_due_schedules(db: Session, limit: int = 20) -> Dict[str, Any]:
    """Find and publish all due scheduled posts."""
    due_ids = find_due_post_ids(db, limit=limit)
    results = []
    for post_id in due_ids:
        results.append(await publish_due_post(db, post_id))

    return {
        "processed": len(results),
        "due_count": len(due_ids),
        "results": results,
        "checked_at": _naive_utc_now().isoformat() + "Z",
    }


# Backwards-compatible stub used by older callers
def schedule_post(post_id: int, when: str):
    return {"status": "scheduled", "post_id": post_id, "when": when}
