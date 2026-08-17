"""Background processing for scheduled posts."""
from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session, joinedload

from app.models.base import Post, PostPlatform, PostStatusEnum, Schedule, SocialAccount
from app.services.publishing_service import PublishingService

logger = logging.getLogger(__name__)


def _naive_utc_now() -> datetime:
    return datetime.utcnow()


def find_due_schedules(db: Session, limit: int = 20) -> List[Schedule]:
    """Return Schedule records that are due for publishing."""
    now = _naive_utc_now()
    return (
        db.query(Schedule)
        .filter(Schedule.is_sent == False, Schedule.scheduled_at <= now)  # noqa: E712
        .order_by(Schedule.scheduled_at.asc())
        .limit(limit)
        .all()
    )


def find_due_post_ids(db: Session, limit: int = 20) -> List[int]:
    """Legacy helper returning post IDs that are due for publishing."""
    schedules = find_due_schedules(db, limit=limit)
    return list(set(s.post_id for s in schedules))


async def publish_due_schedule(db: Session, schedule_id: int) -> Dict[str, Any]:
    """Publish a single due scheduled destination profile and mark its Schedule sent."""
    schedule = db.query(Schedule).filter(Schedule.id == schedule_id).first()
    if not schedule:
        return {"schedule_id": schedule_id, "status": "skipped", "reason": "not_found"}

    if schedule.is_sent:
        return {"schedule_id": schedule_id, "status": "skipped", "reason": "already_sent"}

    post_id = schedule.post_id
    post = (
        db.query(Post)
        .options(joinedload(Post.post_platforms).joinedload(PostPlatform.platform))
        .filter(Post.id == post_id)
        .first()
    )
    if not post:
        return {"schedule_id": schedule_id, "status": "skipped", "reason": "post_not_found"}

    if post.status not in (PostStatusEnum.SCHEDULED, PostStatusEnum.DRAFT):
        # Already handled/cancelled
        schedule.is_sent = True
        schedule.sent_at = _naive_utc_now()
        db.commit()
        return {"schedule_id": schedule_id, "status": "skipped", "reason": f"post_status={post.status.value}"}

    social_account_id = schedule.social_account_id

    # 1. Execution-time SocialAccount Validation (Phase 5 requirement)
    if social_account_id is not None:
        account = db.query(SocialAccount).filter(SocialAccount.id == social_account_id).first()
        if not account:
            schedule.is_sent = True
            schedule.error_message = f"Social account #{social_account_id} not found"
            pp = db.query(PostPlatform).filter(
                PostPlatform.post_id == post_id,
                PostPlatform.social_account_id == social_account_id
            ).first()
            if pp:
                pp.status = PostStatusEnum.FAILED
                pp.error_message = schedule.error_message
            db.commit()
            return {"schedule_id": schedule_id, "status": "failed", "reason": "account_not_found"}

        # Cross-user authorization validation: account must belong to the post's user
        if account.user_id != post.user_id:
            schedule.is_sent = True
            schedule.error_message = f"Social account #{social_account_id} does not belong to post user #{post.user_id}"
            pp = db.query(PostPlatform).filter(
                PostPlatform.post_id == post_id,
                PostPlatform.social_account_id == social_account_id
            ).first()
            if pp:
                pp.status = PostStatusEnum.FAILED
                pp.error_message = schedule.error_message
            db.commit()
            return {"schedule_id": schedule_id, "status": "failed", "reason": "unauthorized_account"}

        # Soft deletion (removed account) validation
        if account.deleted_at is not None:
            schedule.is_sent = True
            schedule.error_message = f"Social account '{account.username}' has been removed"
            pp = db.query(PostPlatform).filter(
                PostPlatform.post_id == post_id,
                PostPlatform.social_account_id == social_account_id
            ).first()
            if pp:
                pp.status = PostStatusEnum.FAILED
                pp.error_message = schedule.error_message
            db.commit()
            return {"schedule_id": schedule_id, "status": "failed", "reason": "account_removed"}

        # Connection & Activity validation: must be connected and active
        if not account.is_connected or not account.is_active:
            schedule.is_sent = True
            schedule.error_message = f"Social account '{account.username}' is disconnected or inactive"
            pp = db.query(PostPlatform).filter(
                PostPlatform.post_id == post_id,
                PostPlatform.social_account_id == social_account_id
            ).first()
            if pp:
                pp.status = PostStatusEnum.FAILED
                pp.error_message = schedule.error_message
            db.commit()
            return {"schedule_id": schedule_id, "status": "failed", "reason": "account_disconnected"}
    else:
        # LEGACY_PLATFORM_SCHEDULE_COMPATIBILITY: Handle legacy schedule rows without social_account_id
        logger.info("Executing legacy schedule without social_account_id for post %s", post_id)

    # 2. Atomic Claiming (Duplicate execution protection)
    schedule.is_sent = True
    schedule.sent_at = _naive_utc_now()
    db.commit()

    logger.info(
        "Publishing due scheduled post %s to social_account %s (schedule_id=%s)",
        post_id,
        social_account_id,
        schedule_id,
    )

    try:
        service = PublishingService(db)
        # Pass exact social_account_id array to publishing service boundary
        target_account_ids = [social_account_id] if social_account_id is not None else None
        result = await service.publish_post(
            post_id=post_id,
            social_account_ids=target_account_ids
        )

        schedule.error_message = None
        
        # Update PostPlatform status for this destination to PUBLISHED
        if social_account_id:
            pp = db.query(PostPlatform).filter(
                PostPlatform.post_id == post_id,
                PostPlatform.social_account_id == social_account_id
            ).first()
            if pp:
                pp.status = PostStatusEnum.PUBLISHED
                pp.published_at = _naive_utc_now()

        # Check if all schedules for this post have been sent
        remaining_unsent = db.query(Schedule).filter(
            Schedule.post_id == post_id,
            Schedule.is_sent == False
        ).count()
        
        if remaining_unsent == 0:
            post.status = PostStatusEnum.PUBLISHED
            post.published_at = _naive_utc_now()

        db.commit()

        try:
            from app.services import notification_service
            refreshed = db.query(Post).filter(Post.id == post_id).first()
            if refreshed:
                notification_service.notify_post_publish_result(
                    db,
                    refreshed,
                    overall_status=result.get("overall_status", "published"),
                    platforms=result.get("platforms") or [],
                )
        except Exception as notif_err:  # noqa: BLE001
            logger.warning("Failed to create scheduled-publish notification: %s", notif_err)

        return {
            "schedule_id": schedule_id,
            "post_id": post_id,
            "social_account_id": social_account_id,
            "status": "published",
            "platforms": result.get("platforms", []),
        }

    except Exception as exc:  # noqa: BLE001
        logger.error(
            "Failed to publish scheduled post %s for social_account %s: %s",
            post_id,
            social_account_id,
            exc,
            exc_info=True
        )
        try:
            schedule.error_message = str(exc)
            schedule.retry_count = (schedule.retry_count or 0) + 1
            schedule.last_retry_at = _naive_utc_now()

            # If retries remain, unmark is_sent so scheduler loop can retry on next tick
            if schedule.retry_count < schedule.max_retries:
                schedule.is_sent = False

            # Update PostPlatform status to FAILED if retries exhausted
            if social_account_id and schedule.retry_count >= schedule.max_retries:
                pp = db.query(PostPlatform).filter(
                    PostPlatform.post_id == post_id,
                    PostPlatform.social_account_id == social_account_id
                ).first()
                if pp:
                    pp.status = PostStatusEnum.FAILED
                    pp.error_message = str(exc)

            # If max retries hit and no active unsent schedules remain, mark overall post FAILED
            if schedule.retry_count >= schedule.max_retries:
                unsent_count = db.query(Schedule).filter(
                    Schedule.post_id == post_id,
                    Schedule.is_sent == False,
                    Schedule.retry_count < Schedule.max_retries
                ).count()
                if unsent_count == 0:
                    post.status = PostStatusEnum.FAILED

            db.commit()
        except Exception:  # noqa: BLE001
            db.rollback()
        return {
            "schedule_id": schedule_id,
            "post_id": post_id,
            "social_account_id": social_account_id,
            "status": "failed",
            "error": str(exc)
        }


async def publish_due_post(db: Session, post_id: int) -> Dict[str, Any]:
    """Legacy helper publishing scheduled destinations associated with the post."""
    schedules = db.query(Schedule).filter(Schedule.post_id == post_id, Schedule.is_sent == False).all()
    results = []
    for s in schedules:
        results.append(await publish_due_schedule(db, s.id))
    return {"post_id": post_id, "results": results}


def check_and_create_missing_schedules(db: Session) -> None:
    """Find scheduled posts that do not have any Schedule records and create them."""
    now = datetime.utcnow()
    posts = (
        db.query(Post)
        .filter(
            Post.status == PostStatusEnum.SCHEDULED,
            Post.scheduled_for.isnot(None),
            Post.scheduled_for <= now,
        )
        .all()
    )
    for post in posts:
        count = db.query(Schedule).filter(Schedule.post_id == post.id).count()
        if count == 0:
            if post.post_platforms:
                for pp in post.post_platforms:
                    schedule = Schedule(
                        post_id=post.id,
                        social_account_id=pp.social_account_id,
                        scheduled_at=post.scheduled_for,
                    )
                    db.add(schedule)
            else:
                schedule = Schedule(
                    post_id=post.id,
                    scheduled_at=post.scheduled_for,
                )
                db.add(schedule)
            db.commit()


async def process_due_schedules(db: Session, limit: int = 20) -> Dict[str, Any]:
    """Find and publish all due scheduled post destinations."""
    # 1. Backwards compatible automatic initialization
    check_and_create_missing_schedules(db)
    
    # 2. Process schedules
    due_schedules = find_due_schedules(db, limit=limit)
    results = []
    for schedule in due_schedules:
        results.append(await publish_due_schedule(db, schedule.id))

    return {
        "processed": len(results),
        "results": results,
        "checked_at": _naive_utc_now().isoformat() + "Z",
    }


# Backwards-compatible stub used by older callers
def schedule_post(post_id: int, when: str):
    return {"status": "scheduled", "post_id": post_id, "when": when}
