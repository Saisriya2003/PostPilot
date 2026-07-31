"""Load PostPilot-published posts for analytics (per social account)."""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.models.base import PostPlatform, PostStatusEnum

logger = logging.getLogger(__name__)


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def load_account_post_rows(
    db: Optional[Session],
    social_account_id: Optional[int],
    *,
    limit: int = 50,
) -> List[PostPlatform]:
    if not db or not social_account_id:
        return []
    try:
        rows = (
            db.query(PostPlatform)
            .filter(PostPlatform.social_account_id == social_account_id)
            .order_by(PostPlatform.published_at.desc())
            .limit(limit * 3)
            .all()
        )
        published = [
            r
            for r in rows
            if r.status == PostStatusEnum.PUBLISHED
            or str(getattr(r.status, "value", r.status)).lower() == "published"
            or bool(r.external_post_id)
        ]
        return (published or rows)[:limit]
    except Exception as e:
        logger.warning("Failed loading PostPilot posts for account %s: %s", social_account_id, e)
        return []


def _caption(row: PostPlatform) -> str:
    post = row.post
    if post is None:
        return ""
    return (getattr(post, "caption", None) or getattr(post, "content", None) or post.title or "") or ""


def _timestamp(row: PostPlatform) -> Optional[str]:
    if row.published_at:
        return _as_utc(row.published_at).isoformat()
    post = row.post
    if post is not None and post.published_at:
        return _as_utc(post.published_at).isoformat()
    if post is not None and post.created_at:
        return _as_utc(post.created_at).isoformat()
    return None


def as_instagram_media(rows: List[PostPlatform]) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for row in rows:
        post_id = row.external_post_id or f"local-{row.id}"
        out.append(
            {
                "id": post_id,
                "media_type": "VIDEO",
                "caption": _caption(row),
                "media_url": "",
                "thumbnail_url": "",
                "permalink": row.external_url or "",
                "timestamp": _timestamp(row),
                "like_count": int(row.likes or 0),
                "comments_count": int(row.comments or 0),
                "_from_db": True,
            }
        )
    return out


def as_facebook_posts(rows: List[PostPlatform]) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for row in rows:
        post_id = row.external_post_id or f"local-{row.id}"
        likes = int(row.likes or 0)
        comments = int(row.comments or 0)
        shares = int(row.shares or 0)
        out.append(
            {
                "id": post_id,
                "message": _caption(row),
                "created_time": _timestamp(row),
                "permalink_url": row.external_url or "",
                "full_picture": "",
                "status_type": "POST",
                "like_count": likes,
                "comments_count": comments,
                "shares_count": shares,
                "total_engagement": likes + comments + shares,
                "_from_db": True,
            }
        )
    return out


def merge_by_id(
    api_posts: List[Dict[str, Any]],
    db_posts: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    by_id: Dict[str, Dict[str, Any]] = {}
    for post in api_posts + db_posts:
        pid = str(post.get("id") or "")
        if not pid:
            continue
        existing = by_id.get(pid)
        if not existing:
            by_id[pid] = dict(post)
            continue
        merged = dict(existing)
        for key, value in post.items():
            if key.startswith("_"):
                merged[key] = value
                continue
            if key in ("like_count", "comments_count", "shares_count", "total_engagement"):
                merged[key] = max(int(merged.get(key) or 0), int(value or 0))
            elif not merged.get(key) and value:
                merged[key] = value
        by_id[pid] = merged

    posts = list(by_id.values())
    posts.sort(
        key=lambda p: p.get("timestamp") or p.get("created_time") or "",
        reverse=True,
    )
    return posts
