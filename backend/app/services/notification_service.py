"""Create and manage user notifications."""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.models.base import Notification, NotificationTypeEnum, Post, PostStatusEnum, SocialAccount


def create_notification(
    db: Session,
    *,
    user_id: int,
    notification_type: NotificationTypeEnum,
    title: str,
    message: str,
    action_url: Optional[str] = None,
    related_entity_type: Optional[str] = None,
    related_entity_id: Optional[int] = None,
    metadata: Optional[Dict[str, Any]] = None,
    commit: bool = True,
) -> Notification:
    notif = Notification(
        user_id=user_id,
        notification_type=notification_type,
        title=title,
        message=message,
        action_url=action_url,
        related_entity_type=related_entity_type,
        related_entity_id=related_entity_id,
        notification_metadata=metadata or {},
        is_read=False,
    )
    db.add(notif)
    if commit:
        db.commit()
        db.refresh(notif)
    else:
        db.flush()
    return notif


def serialize_notification(n: Notification) -> Dict[str, Any]:
    ntype = n.notification_type.value if hasattr(n.notification_type, "value") else str(n.notification_type)
    ui_type = {
        "post_published": "success",
        "post_scheduled": "info",
        "post_failed": "error",
        "account_connected": "success",
        "account_disconnected": "warning",
        "team_invite": "info",
        "analytics_report": "info",
        "comment_received": "info",
        "user_login": "info",
        "user_signup": "success",
    }.get(ntype, "info")

    return {
        "id": n.id,
        "type": ui_type,
        "notification_type": ntype,
        "title": n.title,
        "message": n.message,
        "read": bool(n.is_read),
        "action_url": n.action_url,
        "related_entity_type": n.related_entity_type,
        "related_entity_id": n.related_entity_id,
        "created_at": (n.created_at.isoformat() + "Z") if n.created_at and "Z" not in n.created_at.isoformat() else (n.created_at.isoformat() if n.created_at else None),
        "metadata": n.notification_metadata or {},
    }


def list_notifications(
    db: Session,
    user_id: int,
    *,
    unread_only: bool = False,
    limit: int = 50,
) -> List[Notification]:
    query = db.query(Notification).filter(Notification.user_id == user_id)
    if unread_only:
        query = query.filter(Notification.is_read == False)  # noqa: E712
    return query.order_by(Notification.created_at.desc()).limit(limit).all()


def unread_count(db: Session, user_id: int) -> int:
    return (
        db.query(Notification)
        .filter(Notification.user_id == user_id, Notification.is_read == False)  # noqa: E712
        .count()
    )


def mark_read(db: Session, user_id: int, notification_id: int) -> Optional[Notification]:
    notif = (
        db.query(Notification)
        .filter(Notification.id == notification_id, Notification.user_id == user_id)
        .first()
    )
    if not notif:
        return None
    if not notif.is_read:
        notif.is_read = True
        notif.read_at = datetime.utcnow()
        db.commit()
        db.refresh(notif)
    return notif


def mark_all_read(db: Session, user_id: int) -> int:
    now = datetime.utcnow()
    updated = (
        db.query(Notification)
        .filter(Notification.user_id == user_id, Notification.is_read == False)  # noqa: E712
        .update({"is_read": True, "read_at": now}, synchronize_session=False)
    )
    db.commit()
    return updated


def sync_from_recent_activity(db: Session, user_id: int, days: int = 14) -> int:
    """
    Backfill notifications from recent posts / disconnected accounts
    so the inbox isn't empty after enabling the feature.
    """
    created = 0
    since = datetime.utcnow() - timedelta(days=days)

    posts = (
        db.query(Post)
        .filter(Post.user_id == user_id, Post.created_at >= since)
        .order_by(Post.created_at.desc())
        .limit(40)
        .all()
    )

    for post in posts:
        title_snip = (post.title or "Untitled Post")[:60]
        if post.status == PostStatusEnum.PUBLISHED:
            ntype = NotificationTypeEnum.POST_PUBLISHED
            title = "Post Published"
            message = f'"{title_snip}" was published successfully.'
            when = post.published_at or post.created_at
        elif post.status == PostStatusEnum.FAILED:
            ntype = NotificationTypeEnum.POST_FAILED
            title = "Publishing Failed"
            message = f'"{title_snip}" failed to publish.'
            when = post.updated_at or post.created_at
        elif post.status == PostStatusEnum.SCHEDULED:
            ntype = NotificationTypeEnum.POST_SCHEDULED
            title = "Post Scheduled"
            when_str = (
                post.scheduled_for.strftime("%d %b %Y, %I:%M %p")
                if post.scheduled_for
                else "later"
            )
            message = f'"{title_snip}" is scheduled for {when_str} UTC.'
            when = post.created_at
        else:
            continue

        exists = (
            db.query(Notification)
            .filter(
                Notification.user_id == user_id,
                Notification.related_entity_type == "post",
                Notification.related_entity_id == post.id,
                Notification.notification_type == ntype,
            )
            .first()
        )
        if exists:
            continue

        notif = create_notification(
            db,
            user_id=user_id,
            notification_type=ntype,
            title=title,
            message=message,
            action_url="/posts",
            related_entity_type="post",
            related_entity_id=post.id,
            metadata={"status": post.status.value},
            commit=False,
        )
        if when:
            notif.created_at = when
        created += 1

    disconnected = (
        db.query(SocialAccount)
        .filter(
            SocialAccount.user_id == user_id,
            SocialAccount.is_connected == False,  # noqa: E712
        )
        .all()
    )
    for account in disconnected:
        exists = (
            db.query(Notification)
            .filter(
                Notification.user_id == user_id,
                Notification.related_entity_type == "account",
                Notification.related_entity_id == account.id,
                Notification.notification_type == NotificationTypeEnum.ACCOUNT_DISCONNECTED,
            )
            .first()
        )
        if exists:
            continue
        platform = account.platform.platform_type.value if account.platform else "social"
        create_notification(
            db,
            user_id=user_id,
            notification_type=NotificationTypeEnum.ACCOUNT_DISCONNECTED,
            title="Reconnection Required",
            message=f"Your {platform} account (@{account.username}) needs re-authorization.",
            action_url="/connected-accounts",
            related_entity_type="account",
            related_entity_id=account.id,
            commit=False,
        )
        created += 1

    if created:
        db.commit()
    return created


def ensure_notification_enum_values(db: Session) -> None:
    """Add newer notification enum values on Postgres if missing."""
    from sqlalchemy import text

    for value in ("user_login", "user_signup"):
        try:
            db.execute(text(f"ALTER TYPE notificationtypeenum ADD VALUE IF NOT EXISTS '{value}'"))
            db.commit()
        except Exception:
            db.rollback()


def notify_user_signup(db: Session, user_id: int, *, name: Optional[str] = None) -> None:
    greet = f"Welcome{f', {name}' if name else ''}!"
    create_notification(
        db,
        user_id=user_id,
        notification_type=NotificationTypeEnum.USER_SIGNUP,
        title="Account created",
        message=f"{greet} Your PostPilot account is ready. Connect a social account to start posting.",
        action_url="/connected-accounts",
        related_entity_type="user",
        related_entity_id=user_id,
    )


def notify_user_login(db: Session, user_id: int, *, throttle_minutes: int = 30) -> None:
    """Create a login notification, throttled so rapid reloads don't spam."""
    since = datetime.utcnow() - timedelta(minutes=throttle_minutes)
    recent = (
        db.query(Notification)
        .filter(
            Notification.user_id == user_id,
            Notification.notification_type == NotificationTypeEnum.USER_LOGIN,
            Notification.created_at >= since,
        )
        .first()
    )
    if recent:
        return
    create_notification(
        db,
        user_id=user_id,
        notification_type=NotificationTypeEnum.USER_LOGIN,
        title="Signed in",
        message="You signed in to PostPilot.",
        action_url="/dashboard",
        related_entity_type="user",
        related_entity_id=user_id,
    )


def notify_account_connected(
    db: Session,
    *,
    user_id: int,
    provider: str,
    username: str,
    account_id: int,
) -> None:
    label = (provider or "social").capitalize()
    handle = f"@{username}" if username and not str(username).startswith("@") else (username or label)
    create_notification(
        db,
        user_id=user_id,
        notification_type=NotificationTypeEnum.ACCOUNT_CONNECTED,
        title=f"{label} connected",
        message=f"Your {label} account ({handle}) is connected.",
        action_url="/connected-accounts",
        related_entity_type="account",
        related_entity_id=account_id,
        metadata={"provider": provider, "username": username},
    )


def notify_post_scheduled(db: Session, post: Post) -> None:
    title_snip = (post.title or "Untitled Post")[:60]
    when_str = (
        post.scheduled_for.strftime("%d %b %Y, %I:%M %p")
        if post.scheduled_for
        else "later"
    )
    create_notification(
        db,
        user_id=post.user_id,
        notification_type=NotificationTypeEnum.POST_SCHEDULED,
        title="Post Scheduled",
        message=f'"{title_snip}" is scheduled for {when_str} UTC.',
        action_url="/posts",
        related_entity_type="post",
        related_entity_id=post.id,
    )


def notify_post_publish_result(
    db: Session,
    post: Post,
    *,
    overall_status: str,
    platforms: Optional[List[Dict[str, Any]]] = None,
) -> None:
    title_snip = (post.title or "Untitled Post")[:60]
    platforms = platforms or []
    ok = [p for p in platforms if p.get("status") == "published"]
    failed = [p for p in platforms if p.get("status") == "failed"]

    if overall_status == "published" and not failed:
        names = ", ".join(p.get("platform", "?") for p in ok) or "selected platforms"
        create_notification(
            db,
            user_id=post.user_id,
            notification_type=NotificationTypeEnum.POST_PUBLISHED,
            title="Post Published",
            message=f'"{title_snip}" published to {names}.',
            action_url="/posts",
            related_entity_type="post",
            related_entity_id=post.id,
            metadata={"platforms": platforms},
        )
    elif overall_status == "published" and failed:
        fail_names = ", ".join(p.get("platform", "?") for p in failed)
        create_notification(
            db,
            user_id=post.user_id,
            notification_type=NotificationTypeEnum.POST_PUBLISHED,
            title="Published with Issues",
            message=f'"{title_snip}" published partially. Failed: {fail_names}.',
            action_url="/posts",
            related_entity_type="post",
            related_entity_id=post.id,
            metadata={"platforms": platforms},
        )
        create_notification(
            db,
            user_id=post.user_id,
            notification_type=NotificationTypeEnum.POST_FAILED,
            title="Publishing Failed",
            message=f'"{title_snip}" failed on {fail_names}.',
            action_url="/posts",
            related_entity_type="post",
            related_entity_id=post.id,
            metadata={"platforms": failed},
        )
    else:
        detail = failed[0].get("error_message") if failed else "Unknown error"
        create_notification(
            db,
            user_id=post.user_id,
            notification_type=NotificationTypeEnum.POST_FAILED,
            title="Publishing Failed",
            message=f'"{title_snip}" failed to publish. {detail}',
            action_url="/posts",
            related_entity_type="post",
            related_entity_id=post.id,
            metadata={"platforms": platforms},
        )
