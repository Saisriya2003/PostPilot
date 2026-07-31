"""
Facebook Page Analytics Service
Fetches page stats, posts, and engagement from Meta Graph API
"""
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta, timezone
import httpx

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


class FacebookAnalyticsService:
    """Service to fetch Facebook Page analytics via Graph API"""

    API_BASE = "https://graph.facebook.com/v18.0"

    def __init__(
        self,
        access_token: str,
        page_id: str,
        social_account_id: Optional[int] = None,
        db=None,
    ):
        self.access_token = access_token
        self.page_id = page_id
        self.social_account_id = social_account_id
        self.db = db
        self._last_permission_notice: Optional[str] = None

    async def get_page_info(self) -> Dict[str, Any]:
        """Get Facebook Page profile stats."""
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(
                    f"{self.API_BASE}/{self.page_id}",
                    params={
                        "fields": (
                            "id,name,username,fan_count,followers_count,about,"
                            "picture.type(large){url},link,category,website"
                        ),
                        "access_token": self.access_token,
                    },
                )
                if response.status_code >= 400:
                    raise ValueError(
                        f"Facebook page info failed ({response.status_code}): {response.text[:400]}"
                    )
                data = response.json()
                if data.get("error"):
                    raise ValueError(f"Facebook API error: {data['error']}")

                picture = data.get("picture") or {}
                picture_url = None
                if isinstance(picture, dict):
                    picture_url = (picture.get("data") or {}).get("url") or picture.get("url")

                followers = (
                    data.get("followers_count")
                    or data.get("fan_count")
                    or 0
                )

                return {
                    "account_id": data.get("id") or self.page_id,
                    "name": data.get("name") or "",
                    "username": data.get("username") or data.get("name") or "",
                    "about": data.get("about") or "",
                    "category": data.get("category") or "",
                    "website": data.get("website") or "",
                    "link": data.get("link") or "",
                    "profile_picture": picture_url,
                    "followers_count": int(followers or 0),
                    "fan_count": int(data.get("fan_count") or followers or 0),
                }
        except Exception as e:
            logger.error(f"Failed to get Facebook page info: {e}")
            raise

    async def get_all_posts(self, limit: int = 50) -> List[Dict[str, Any]]:
        """
        Fetch recent page posts (Graph API + PostPilot-published posts).
        """
        from app.services.analytics.local_posts import (
            as_facebook_posts,
            load_account_post_rows,
            merge_by_id,
        )

        api_posts: List[Dict[str, Any]] = []
        last_error: Optional[str] = None
        try:
            endpoints = [
                f"{self.API_BASE}/{self.page_id}/published_posts",
                f"{self.API_BASE}/{self.page_id}/posts",
            ]
            basic_fields = (
                "id,message,story,created_time,permalink_url,full_picture,status_type"
            )

            async with httpx.AsyncClient(timeout=60.0) as client:
                for endpoint in endpoints:
                    url: Optional[str] = endpoint
                    params: Optional[Dict[str, Any]] = {
                        "fields": basic_fields,
                        "access_token": self.access_token,
                        "limit": min(50, max(1, limit)),
                    }
                    try:
                        batch: List[Dict[str, Any]] = []
                        while url and len(batch) < limit:
                            response = await client.get(url, params=params)
                            if response.status_code >= 400:
                                last_error = response.text[:500]
                                raise ValueError(
                                    f"Facebook posts fetch failed ({response.status_code}): {last_error}"
                                )
                            data = response.json()
                            if data.get("error"):
                                last_error = str(data["error"])
                                raise ValueError(f"Facebook API error: {data['error']}")

                            items = data.get("data") or []
                            if not items:
                                break

                            for item in items:
                                batch.append(self._format_post(item))
                                if len(batch) >= limit:
                                    break

                            next_url = (data.get("paging") or {}).get("next")
                            url = next_url
                            params = None

                        if batch:
                            await self._enrich_post_engagement(client, batch[:limit])
                            api_posts = batch[:limit]
                            break
                    except ValueError as e:
                        last_error = str(e)
                        logger.warning("Facebook endpoint %s failed: %s", endpoint, e)
                        continue
        except Exception as e:
            last_error = str(e)[:180]
            logger.warning("Facebook API posts fetch failed, will use PostPilot posts: %s", e)

        db_posts = as_facebook_posts(
            load_account_post_rows(self.db, self.social_account_id, limit=limit)
        )
        merged = merge_by_id(api_posts, db_posts)[:limit]

        if not api_posts and db_posts:
            self._last_permission_notice = (
                "Showing posts you’ve published from PostPilot"
                + (f" (Facebook API: {last_error})." if last_error else ".")
            )
        elif not merged:
            self._last_permission_notice = (
                "No Facebook posts found yet. Publish from PostPilot to see them here."
            )
        else:
            self._last_permission_notice = None

        return merged

    async def _enrich_post_engagement(
        self, client: httpx.AsyncClient, posts: List[Dict[str, Any]]
    ) -> None:
        """Try to attach reactions/comments/shares when the token allows it."""
        if not posts:
            return
        # Probe first post only — if forbidden, skip all enrichment quickly
        first_id = posts[0].get("id")
        try:
            probe = await client.get(
                f"{self.API_BASE}/{first_id}",
                params={
                    "fields": "shares,reactions.summary(true),comments.summary(true),likes.summary(true)",
                    "access_token": self.access_token,
                },
            )
            if probe.status_code >= 400 or (probe.json() or {}).get("error"):
                logger.info("Skipping Facebook engagement enrichment (permission not available)")
                return
            data = probe.json()
            enriched = self._format_post({**data, "id": first_id, "message": posts[0].get("message")})
            posts[0]["like_count"] = enriched["like_count"]
            posts[0]["comments_count"] = enriched["comments_count"]
            posts[0]["shares_count"] = enriched["shares_count"]
            posts[0]["total_engagement"] = enriched["total_engagement"]
        except Exception:
            return

        for post in posts[1:]:
            post_id = post.get("id")
            if not post_id:
                continue
            try:
                response = await client.get(
                    f"{self.API_BASE}/{post_id}",
                    params={
                        "fields": "shares,reactions.summary(true),comments.summary(true),likes.summary(true)",
                        "access_token": self.access_token,
                    },
                )
                if response.status_code >= 400:
                    continue
                data = response.json()
                if data.get("error"):
                    continue
                enriched = self._format_post({**data, "id": post_id, "message": post.get("message")})
                post["like_count"] = enriched["like_count"]
                post["comments_count"] = enriched["comments_count"]
                post["shares_count"] = enriched["shares_count"]
                post["total_engagement"] = enriched["total_engagement"]
            except Exception:
                continue

    def rank_top_posts(
        self, posts: List[Dict[str, Any]], limit: int = 10, days: int = 30
    ) -> List[Dict[str, Any]]:
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        ranked: List[Dict[str, Any]] = []
        for post in posts:
            created = _parse_iso_utc(post.get("created_time") or post.get("timestamp"))
            if created is None or created >= cutoff:
                item = dict(post)
                item["total_engagement"] = int(item.get("like_count") or 0) + int(
                    item.get("comments_count") or 0
                ) + int(item.get("shares_count") or 0)
                ranked.append(item)
        ranked.sort(key=lambda x: x.get("total_engagement", 0), reverse=True)
        return ranked[:limit]

    async def get_post_comments(self, post_id: str, limit: int = 20) -> List[Dict[str, Any]]:
        try:
            comments: List[Dict[str, Any]] = []
            url: Optional[str] = f"{self.API_BASE}/{post_id}/comments"
            params: Optional[Dict[str, Any]] = {
                "fields": "id,message,created_time,from,like_count",
                "access_token": self.access_token,
                "limit": min(50, max(1, limit)),
                "filter": "toplevel",
            }
            async with httpx.AsyncClient(timeout=30.0) as client:
                while url and len(comments) < limit:
                    response = await client.get(url, params=params)
                    if response.status_code >= 400:
                        logger.warning(
                            "Facebook comments failed for %s: %s",
                            post_id,
                            response.text[:300],
                        )
                        break
                    data = response.json()
                    items = data.get("data") or []
                    if not items:
                        break
                    for item in items:
                        from_user = item.get("from") or {}
                        comments.append(
                            {
                                "id": item.get("id"),
                                "username": from_user.get("name") or "Facebook user",
                                "text": item.get("message") or "",
                                "timestamp": item.get("created_time"),
                                "like_count": int(item.get("like_count") or 0),
                            }
                        )
                    url = (data.get("paging") or {}).get("next")
                    params = None
            return comments[:limit]
        except Exception as e:
            logger.warning(f"Failed to get Facebook comments: {e}")
            return []

    async def get_recent_comments(
        self,
        post_limit: int = 5,
        posts: Optional[List[Dict[str, Any]]] = None,
    ) -> List[Dict[str, Any]]:
        source = posts if posts is not None else await self.get_all_posts(limit=post_limit)
        source = source[:post_limit]
        all_comments: List[Dict[str, Any]] = []
        for post in source:
            caption = (post.get("message") or post.get("caption") or "")[:50]
            comments = await self.get_post_comments(post["id"], limit=15)
            for comment in comments:
                comment["media_caption"] = f"{caption}..." if caption else ""
                comment["post_id"] = post["id"]
            all_comments.extend(comments)
        all_comments.sort(key=lambda x: x.get("timestamp") or "", reverse=True)
        return all_comments

    async def get_page_insights(self) -> Dict[str, Any]:
        """Best-effort page insights (requires Insights permissions)."""
        metrics = [
            "page_impressions",
            "page_post_engagements",
            "page_fans",
            "page_views_total",
        ]
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(
                    f"{self.API_BASE}/{self.page_id}/insights",
                    params={
                        "metric": ",".join(metrics),
                        "period": "day",
                        "date_preset": "last_30d",
                        "access_token": self.access_token,
                    },
                )
                if response.status_code >= 400:
                    logger.warning("Facebook page insights unavailable: %s", response.text[:300])
                    return {}
                data = response.json()
                if data.get("error"):
                    logger.warning("Facebook page insights error: %s", data["error"])
                    return {}

                summary: Dict[str, Any] = {}
                for item in data.get("data") or []:
                    name = item.get("name")
                    values = item.get("values") or []
                    total = 0
                    latest = 0
                    for entry in values:
                        val = int(entry.get("value") or 0)
                        total += val
                        latest = val
                    summary[name] = {"total_30d": total, "latest": latest}
                return summary
        except Exception as e:
            logger.warning(f"Failed to get Facebook page insights: {e}")
            return {}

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
        logger.info("Fetching comprehensive Facebook analytics...")
        page_info = await self.get_page_info()

        posts: List[Dict[str, Any]] = []
        permission_notice = None
        try:
            posts = await self.get_all_posts(limit=50)
        except Exception as e:
            err = str(e)
            logger.warning(f"Facebook posts unavailable: {e}")
            permission_notice = f"Could not load page posts ({err[:180]})."

        # Prefer recent posts, but always fall back to showing what we have
        top_posts = self.rank_top_posts(posts, limit=10, days=30) if posts else []
        if posts and not top_posts:
            top_posts = self.rank_top_posts(posts, limit=10, days=36500)

        recent_comments: List[Dict[str, Any]] = []
        # Skip comment crawl when we already know engagement permissions are missing
        can_read_engagement = any(
            int(p.get("like_count") or 0) + int(p.get("comments_count") or 0) > 0 for p in posts
        )
        if posts and can_read_engagement:
            try:
                recent_comments = await self.get_recent_comments(post_limit=5, posts=posts)
            except Exception as e:
                logger.warning(f"Facebook comments unavailable: {e}")

        engagement = self.calculate_engagement_metrics(posts)
        insights = await self.get_page_insights()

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

        logger.info("Successfully fetched Facebook analytics (%s posts)", len(posts))
        return {
            "account": {
                **page_info,
                "following_count": 0,
                "media_count": max(engagement["post_count"], len(posts)),
            },
            "posts": posts,
            "media_posts": media_posts,
            "top_posts": top_compatible,
            "recent_comments": recent_comments[:20],
            "engagement_metrics": engagement,
            "page_insights": insights,
            "permission_notice": permission_notice or self._last_permission_notice,
            "last_updated": datetime.now(timezone.utc).isoformat(),
        }

    def _format_post(self, post: Dict[str, Any]) -> Dict[str, Any]:
        reactions = ((post.get("reactions") or {}).get("summary") or {})
        likes = ((post.get("likes") or {}).get("summary") or {})
        comments = ((post.get("comments") or {}).get("summary") or {})
        shares = post.get("shares") or {}

        like_count = int(
            reactions.get("total_count")
            or likes.get("total_count")
            or 0
        )
        comments_count = int(comments.get("total_count") or 0)
        shares_count = int(shares.get("count") or 0)

        return {
            "id": post.get("id"),
            "message": post.get("message") or post.get("story") or "",
            "created_time": post.get("created_time"),
            "permalink_url": post.get("permalink_url") or "",
            "full_picture": post.get("full_picture") or "",
            "status_type": post.get("status_type") or "status",
            "like_count": like_count,
            "comments_count": comments_count,
            "shares_count": shares_count,
            "total_engagement": like_count + comments_count + shares_count,
        }
