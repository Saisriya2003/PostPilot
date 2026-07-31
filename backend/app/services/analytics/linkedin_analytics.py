"""
LinkedIn member analytics service.

Fetches profile info, recent posts (LinkedIn API + local published posts),
and engagement via socialActions when permissions allow.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.integrations.linkedin_client import LinkedInClient
from app.models.base import PostPlatform, PostStatusEnum

logger = logging.getLogger(__name__)


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _parse_iso_utc(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    text = str(value).strip().replace("Z", "+00:00")
    if len(text) >= 5 and text[-5] in "+-" and text[-3] != ":":
        text = f"{text[:-2]}:{text[-2:]}"
    try:
        return _as_utc(datetime.fromisoformat(text))
    except ValueError:
        return None


class LinkedInAnalyticsService:
    """Analytics for a connected LinkedIn personal member account."""

    def __init__(
        self,
        access_token: str,
        member_id: str,
        display_name: Optional[str] = None,
        username: Optional[str] = None,
        followers_count: int = 0,
        social_account_id: Optional[int] = None,
        db: Optional[Session] = None,
    ):
        self.access_token = access_token
        self.member_id = member_id
        self.display_name = display_name or ""
        self.username = username or ""
        self.followers_count = followers_count or 0
        self.social_account_id = social_account_id
        self.db = db
        self.client = LinkedInClient()

    async def get_account_info(self) -> Dict[str, Any]:
        try:
            info = await self.client.get_user_info(self.access_token)
            return {
                "account_id": info.get("user_id") or self.member_id,
                "name": info.get("full_name") or self.display_name,
                "username": info.get("email") or self.username or info.get("full_name") or "",
                "about": "",
                "category": "LinkedIn Member",
                "website": "",
                "link": info.get("profile_url") or "",
                "profile_picture": info.get("picture") or None,
                "followers_count": int(self.followers_count or 0),
                "fan_count": int(self.followers_count or 0),
                "following_count": 0,
            }
        except Exception as e:
            logger.warning("LinkedIn userinfo failed, using stored account fields: %s", e)
            return {
                "account_id": self.member_id,
                "name": self.display_name,
                "username": self.username or self.display_name,
                "about": "",
                "category": "LinkedIn Member",
                "website": "",
                "link": "",
                "profile_picture": None,
                "followers_count": int(self.followers_count or 0),
                "fan_count": int(self.followers_count or 0),
                "following_count": 0,
            }

    async def get_all_posts(self, limit: int = 50) -> List[Dict[str, Any]]:
        api_posts: List[Dict[str, Any]] = []
        permission_notice: Optional[str] = None
        try:
            api_posts = await self.client.list_member_posts(
                self.access_token, self.member_id, count=limit
            )
        except Exception as e:
            permission_notice = str(e)[:180]
            logger.warning("LinkedIn API post listing failed: %s", e)

        db_posts = self._posts_from_db(limit=limit)
        merged = self._merge_posts(api_posts, db_posts)[:limit]

        if merged:
            await self._enrich_engagement(merged)

        # Attach notice on empty API results for UI
        if not api_posts and db_posts:
            self._last_permission_notice = (
                "LinkedIn doesn’t allow reading your full post history with the current app permissions. "
                "Showing posts you’ve published from PostPilot. Reactions may stay at 0."
            )
        elif not api_posts and not db_posts:
            self._last_permission_notice = (
                "No LinkedIn posts found yet. Publish a post to LinkedIn from PostPilot to see it here."
            )
        else:
            self._last_permission_notice = None

        return merged

    def _posts_from_db(self, limit: int = 50) -> List[Dict[str, Any]]:
        if not self.db or not self.social_account_id:
            return []
        try:
            rows = (
                self.db.query(PostPlatform)
                .filter(PostPlatform.social_account_id == self.social_account_id)
                .order_by(PostPlatform.published_at.desc())
                .limit(limit * 3)
                .all()
            )
            # Prefer published rows; keep others if nothing published yet
            published = [
                r
                for r in rows
                if r.status == PostStatusEnum.PUBLISHED
                or str(getattr(r.status, "value", r.status)).lower() == "published"
                or bool(r.external_post_id)
            ]
            rows = (published or rows)[:limit]
            posts: List[Dict[str, Any]] = []
            for row in rows:
                post = row.post
                text = ""
                if post is not None:
                    text = post.content or post.title or ""
                created = None
                if row.published_at:
                    created = _as_utc(row.published_at).isoformat()
                elif post is not None and post.published_at:
                    created = _as_utc(post.published_at).isoformat()
                post_id = row.external_post_id or f"local-{row.id}"
                posts.append(
                    {
                        "id": post_id,
                        "message": text,
                        "created_time": created,
                        "permalink_url": row.external_url
                        or (f"https://www.linkedin.com/feed/update/{post_id}" if row.external_post_id else ""),
                        "full_picture": "",
                        "status_type": "POST",
                        "like_count": int(row.likes or 0),
                        "comments_count": int(row.comments or 0),
                        "shares_count": int(row.shares or 0),
                        "total_engagement": int(row.likes or 0)
                        + int(row.comments or 0)
                        + int(row.shares or 0),
                        "_from_db": True,
                        "_post_platform_id": row.id,
                    }
                )
            return posts
        except Exception as e:
            logger.warning("Failed loading LinkedIn posts from DB: %s", e)
            return []

    def _merge_posts(
        self, api_posts: List[Dict[str, Any]], db_posts: List[Dict[str, Any]]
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
            # Prefer higher engagement / richer fields
            merged = dict(existing)
            for key in ("message", "created_time", "permalink_url", "full_picture", "status_type"):
                if not merged.get(key) and post.get(key):
                    merged[key] = post[key]
            for key in ("like_count", "comments_count", "shares_count", "total_engagement"):
                merged[key] = max(int(merged.get(key) or 0), int(post.get(key) or 0))
            if post.get("_post_platform_id"):
                merged["_post_platform_id"] = post["_post_platform_id"]
            by_id[pid] = merged

        posts = list(by_id.values())
        posts.sort(key=lambda p: p.get("created_time") or "", reverse=True)
        return posts

    async def _enrich_engagement(self, posts: List[Dict[str, Any]]) -> None:
        for post in posts:
            post_id = post.get("id")
            if not post_id or str(post_id).startswith("local-"):
                continue
            try:
                stats = await self.client.get_post_analytics(self.access_token, str(post_id))
                likes = int(stats.get("likes") or 0)
                comments = int(stats.get("comments") or 0)
                shares = int(stats.get("shares") or 0)
                # Keep existing DB values if API returns zeros but we already have counts
                if likes or comments or shares:
                    post["like_count"] = likes
                    post["comments_count"] = comments
                    post["shares_count"] = shares
                post["total_engagement"] = (
                    int(post.get("like_count") or 0)
                    + int(post.get("comments_count") or 0)
                    + int(post.get("shares_count") or 0)
                )
                # Persist back to DB when possible
                if self.db and post.get("_post_platform_id"):
                    row = (
                        self.db.query(PostPlatform)
                        .filter(PostPlatform.id == post["_post_platform_id"])
                        .first()
                    )
                    if row:
                        row.likes = int(post.get("like_count") or 0)
                        row.comments = int(post.get("comments_count") or 0)
                        row.shares = int(post.get("shares_count") or 0)
            except Exception as e:
                logger.debug("Engagement enrich failed for %s: %s", post_id, e)
        if self.db:
            try:
                self.db.commit()
            except Exception:
                self.db.rollback()

    def rank_top_posts(
        self, posts: List[Dict[str, Any]], limit: int = 10, days: int = 30
    ) -> List[Dict[str, Any]]:
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        ranked: List[Dict[str, Any]] = []
        for post in posts:
            created = _parse_iso_utc(post.get("created_time") or post.get("timestamp"))
            if created is None or created >= cutoff:
                item = dict(post)
                item["total_engagement"] = (
                    int(item.get("like_count") or 0)
                    + int(item.get("comments_count") or 0)
                    + int(item.get("shares_count") or 0)
                )
                ranked.append(item)
        ranked.sort(key=lambda x: x.get("total_engagement", 0), reverse=True)
        return ranked[:limit]

    def calculate_engagement_metrics(self, posts: List[Dict[str, Any]]) -> Dict[str, Any]:
        if not posts:
            return {
                "total_likes": 0,
                "total_comments": 0,
                "total_shares": 0,
                "total_engagement": 0,
                "average_likes": 0,
                "average_comments": 0,
                "average_engagement": 0,
                "post_count": 0,
            }
        total_likes = sum(int(p.get("like_count") or 0) for p in posts)
        total_comments = sum(int(p.get("comments_count") or 0) for p in posts)
        total_shares = sum(int(p.get("shares_count") or 0) for p in posts)
        total_engagement = total_likes + total_comments + total_shares
        count = len(posts)
        return {
            "total_likes": total_likes,
            "total_comments": total_comments,
            "total_shares": total_shares,
            "total_engagement": total_engagement,
            "average_likes": round(total_likes / count, 2) if count else 0,
            "average_comments": round(total_comments / count, 2) if count else 0,
            "average_engagement": round(total_engagement / count, 2) if count else 0,
            "post_count": count,
        }

    async def get_comprehensive_analytics(self) -> Dict[str, Any]:
        logger.info("Fetching comprehensive LinkedIn analytics...")
        self._last_permission_notice = None
        account_info = await self.get_account_info()
        posts = await self.get_all_posts(limit=50)

        top_posts = self.rank_top_posts(posts, limit=10, days=30) if posts else []
        if posts and not top_posts:
            top_posts = self.rank_top_posts(posts, limit=10, days=36500)

        engagement = self.calculate_engagement_metrics(posts)

        media_posts = [
            {
                **p,
                "caption": p.get("message") or "",
                "timestamp": p.get("created_time"),
                "media_url": p.get("full_picture") or "",
                "thumbnail_url": p.get("full_picture") or "",
                "permalink": p.get("permalink_url") or "",
                "media_type": p.get("status_type") or "POST",
            }
            for p in posts
        ]
        top_compatible = [
            {
                **p,
                "caption": p.get("message") or "",
                "timestamp": p.get("created_time"),
                "media_url": p.get("full_picture") or "",
                "thumbnail_url": p.get("full_picture") or "",
                "permalink": p.get("permalink_url") or "",
                "media_type": p.get("status_type") or "POST",
            }
            for p in top_posts
        ]

        logger.info("Successfully fetched LinkedIn analytics (%s posts)", len(posts))
        return {
            "account": {
                **account_info,
                "media_count": max(engagement["post_count"], len(posts)),
            },
            "posts": posts,
            "media_posts": media_posts,
            "top_posts": top_compatible,
            "recent_comments": [],
            "engagement_metrics": engagement,
            "page_insights": {},
            "permission_notice": getattr(self, "_last_permission_notice", None),
            "last_updated": datetime.now(timezone.utc).isoformat(),
        }
