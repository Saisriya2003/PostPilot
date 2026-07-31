"""
Instagram Analytics Service
Fetches comprehensive analytics data from Instagram Graph API
"""
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta, timezone
import httpx

logger = logging.getLogger(__name__)


def _as_utc(dt: datetime) -> datetime:
    """Normalize any datetime to timezone-aware UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _parse_iso_utc(value: Optional[str]) -> Optional[datetime]:
    """Parse Instagram ISO timestamps into aware UTC datetimes."""
    if not value:
        return None
    text = str(value).strip().replace("Z", "+00:00")
    # Graph API often returns +0000; fromisoformat needs +00:00
    if len(text) >= 5 and text[-5] in "+-" and text[-3] != ":":
        text = f"{text[:-2]}:{text[-2:]}"
    try:
        return _as_utc(datetime.fromisoformat(text))
    except ValueError:
        return None


class InstagramAnalyticsService:
    """Service to fetch Instagram Business account analytics"""
    
    API_BASE = "https://graph.facebook.com/v18.0"
    
    def __init__(
        self,
        access_token: str,
        instagram_account_id: str,
        social_account_id: Optional[int] = None,
        db=None,
    ):
        """
        Initialize Instagram Analytics Service
        
        Args:
            access_token: Valid Instagram/Facebook access token
            instagram_account_id: Instagram Business Account ID
            social_account_id: Local SocialAccount.id for PostPilot-published posts
            db: SQLAlchemy session
        """
        self.access_token = access_token
        self.instagram_account_id = instagram_account_id
        self.social_account_id = social_account_id
        self.db = db
        self._last_permission_notice: Optional[str] = None
    
    async def get_account_info(self) -> Dict[str, Any]:
        """
        Get Instagram account information
        
        Returns:
            Dict with account info
        """
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(
                    f"{self.API_BASE}/{self.instagram_account_id}",
                    params={
                        'fields': 'username,name,biography,website,profile_picture_url,followers_count,follows_count,media_count',
                        'access_token': self.access_token
                    }
                )
                response.raise_for_status()
                data = response.json()
                
                return {
                    "account_id": data.get('id'),
                    "username": data.get('username'),
                    "name": data.get('name', ''),
                    "biography": data.get('biography', ''),
                    "website": data.get('website', ''),
                    "profile_picture": data.get('profile_picture_url'),
                    "followers_count": data.get('followers_count', 0),
                    "following_count": data.get('follows_count', 0),
                    "media_count": data.get('media_count', 0)
                }
                
        except httpx.HTTPError as e:
            logger.error(f"Failed to get Instagram account info: {e}")
            raise
        except Exception as e:
            logger.error(f"Error getting account info: {e}")
            raise
    
    async def get_all_media(self, limit: int = 50) -> List[Dict[str, Any]]:
        """
        Get media posts from the account (API + PostPilot-published posts).
        """
        from app.services.analytics.local_posts import (
            as_instagram_media,
            load_account_post_rows,
            merge_by_id,
        )

        api_media: List[Dict[str, Any]] = []
        api_error: Optional[str] = None
        try:
            url: Optional[str] = f"{self.API_BASE}/{self.instagram_account_id}/media"
            params: Optional[Dict[str, Any]] = {
                "fields": "id,caption,media_type,media_url,thumbnail_url,permalink,timestamp,like_count,comments_count",
                "access_token": self.access_token,
                "limit": min(50, max(1, limit)),
            }

            async with httpx.AsyncClient(timeout=60.0) as client:
                while url and len(api_media) < limit:
                    response = await client.get(url, params=params)
                    if response.status_code >= 400:
                        detail = response.text
                        try:
                            detail = response.json()
                        except Exception:
                            pass
                        raise httpx.HTTPStatusError(
                            f"Instagram media fetch failed ({response.status_code}): {detail}",
                            request=response.request,
                            response=response,
                        )
                    data = response.json()
                    if data.get("error"):
                        raise ValueError(f"Instagram API error: {data['error']}")

                    media_items = data.get("data", []) or []
                    if not media_items:
                        break

                    for media in media_items:
                        api_media.append(self._format_media_data(media))
                        if len(api_media) >= limit:
                            break

                    next_url = (data.get("paging") or {}).get("next")
                    url = next_url
                    params = None
        except Exception as e:
            api_error = str(e)[:180]
            logger.warning("Instagram API media fetch failed, will use PostPilot posts: %s", e)

        db_media = as_instagram_media(
            load_account_post_rows(self.db, self.social_account_id, limit=limit)
        )
        merged = merge_by_id(api_media, db_media)[:limit]

        if not api_media and db_media:
            self._last_permission_notice = (
                "Showing posts you’ve published from PostPilot"
                + (f" (Instagram API: {api_error})." if api_error else ".")
            )
        elif not merged:
            self._last_permission_notice = (
                "No Instagram posts found yet. Publish from PostPilot to see them here."
            )
        else:
            self._last_permission_notice = None

        return merged

    def rank_top_posts(
        self, media_posts: List[Dict[str, Any]], limit: int = 10, days: int = 30
    ) -> List[Dict[str, Any]]:
        """Rank posts by engagement from an already-fetched media list."""
        cutoff_date = datetime.now(timezone.utc) - timedelta(days=days)
        recent_media: List[Dict[str, Any]] = []

        for media in media_posts:
            post_date = _parse_iso_utc(media.get("timestamp"))
            if post_date is None or post_date >= cutoff_date:
                item = dict(media)
                item["total_engagement"] = int(item.get("like_count") or 0) + int(
                    item.get("comments_count") or 0
                )
                recent_media.append(item)

        recent_media.sort(key=lambda x: x.get("total_engagement", 0), reverse=True)
        return recent_media[:limit]

    async def get_top_posts(self, limit: int = 10, days: int = 30) -> List[Dict[str, Any]]:
        """Get top performing posts by engagement."""
        try:
            all_media = await self.get_all_media(limit=100)
            return self.rank_top_posts(all_media, limit=limit, days=days)
        except Exception as e:
            logger.error(f"Failed to get top posts: {e}")
            raise

    async def get_media_comments(self, media_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        """
        Get comments for a specific media post
        """
        try:
            comments: List[Dict[str, Any]] = []
            url: Optional[str] = f"{self.API_BASE}/{media_id}/comments"
            params: Optional[Dict[str, Any]] = {
                "fields": "id,text,username,timestamp,like_count",
                "access_token": self.access_token,
                "limit": min(50, max(1, limit)),
            }

            async with httpx.AsyncClient(timeout=30.0) as client:
                while url and len(comments) < limit:
                    response = await client.get(url, params=params)
                    if response.status_code >= 400:
                        logger.warning(
                            "Comments fetch failed for %s: %s", media_id, response.text[:300]
                        )
                        break
                    data = response.json()
                    comment_items = data.get("data", []) or []
                    if not comment_items:
                        break
                    comments.extend(comment_items)
                    url = (data.get("paging") or {}).get("next")
                    params = None

            return comments[:limit]

        except Exception as e:
            logger.error(f"Failed to get Instagram comments: {e}")
            return []

    async def get_all_comments(
        self,
        media_limit: int = 10,
        media_posts: Optional[List[Dict[str, Any]]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Get recent comments across multiple posts.
        Pass media_posts to avoid a second media fetch.
        """
        try:
            posts = media_posts if media_posts is not None else await self.get_all_media(limit=media_limit)
            posts = posts[:media_limit]
            all_comments: List[Dict[str, Any]] = []

            for media in posts:
                try:
                    comments = await self.get_media_comments(media["id"], limit=20)
                    caption = (media.get("caption") or "")[:50]
                    for comment in comments:
                        comment["media_id"] = media["id"]
                        comment["media_caption"] = f"{caption}..." if caption else ""
                    all_comments.extend(comments)
                except Exception as e:
                    logger.warning(f"Failed to get comments for media {media.get('id')}: {e}")
                    continue

            all_comments.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
            return all_comments

        except Exception as e:
            logger.error(f"Failed to get all comments: {e}")
            return []

    async def get_media_insights(self, media_id: str) -> Dict[str, Any]:
        """
        Get insights for a specific media post (impressions, reach, engagement)
        Note: Only available for Instagram Business accounts
        """
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(
                    f"{self.API_BASE}/{media_id}/insights",
                    params={
                        "metric": "impressions,reach,engagement,saved",
                        "access_token": self.access_token,
                    },
                )
                response.raise_for_status()
                data = response.json()

                insights = {}
                for item in data.get("data", []):
                    insights[item["name"]] = item["values"][0]["value"]

                return insights

        except httpx.HTTPError as e:
            logger.warning(f"Failed to get media insights: {e}")
            return {}
        except Exception as e:
            logger.warning(f"Error getting insights: {e}")
            return {}

    def calculate_engagement_metrics(self, media_posts: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Calculate engagement metrics across posts
        """
        if not media_posts:
            return {
                "total_likes": 0,
                "total_comments": 0,
                "total_engagement": 0,
                "average_likes": 0,
                "average_comments": 0,
                "average_engagement": 0,
                "engagement_rate": 0,
                "post_count": 0,
            }

        total_likes = sum(int(m.get("like_count") or 0) for m in media_posts)
        total_comments = sum(int(m.get("comments_count") or 0) for m in media_posts)
        total_engagement = total_likes + total_comments

        post_count = len(media_posts)

        avg_likes = total_likes / post_count if post_count > 0 else 0
        avg_comments = total_comments / post_count if post_count > 0 else 0
        avg_engagement = total_engagement / post_count if post_count > 0 else 0

        return {
            "total_likes": total_likes,
            "total_comments": total_comments,
            "total_engagement": total_engagement,
            "average_likes": round(avg_likes, 2),
            "average_comments": round(avg_comments, 2),
            "average_engagement": round(avg_engagement, 2),
            "post_count": post_count,
        }

    async def get_comprehensive_analytics(self) -> Dict[str, Any]:
        """
        Get comprehensive analytics including account, posts, and engagement.
        Fetches media once and derives top posts + comments from that list.
        """
        try:
            logger.info("Fetching comprehensive Instagram analytics...")

            account_info = await self.get_account_info()
            media_posts = await self.get_all_media(limit=50)
            top_posts = self.rank_top_posts(media_posts, limit=10, days=30)
            recent_comments = await self.get_all_comments(
                media_limit=5, media_posts=media_posts
            )
            engagement_metrics = self.calculate_engagement_metrics(media_posts)

            logger.info("Successfully fetched Instagram analytics")

            result = {
                "account": account_info,
                "media_posts": media_posts,
                "top_posts": top_posts,
                "recent_comments": recent_comments[:20],
                "engagement_metrics": engagement_metrics,
                "last_updated": datetime.now(timezone.utc).isoformat(),
            }
            if self._last_permission_notice:
                result["permission_notice"] = self._last_permission_notice
            return result

        except Exception as e:
            logger.error(f"Failed to get comprehensive analytics: {e}")
            raise
    
    def _format_media_data(self, media: Dict[str, Any]) -> Dict[str, Any]:
        """
        Format raw media data from Instagram API
        
        Args:
            media: Raw media data from API
            
        Returns:
            Formatted media dict
        """
        return {
            "id": media.get('id'),
            "media_type": media.get('media_type'),  # IMAGE, VIDEO, CAROUSEL_ALBUM
            "caption": media.get('caption', ''),
            "media_url": media.get('media_url', ''),
            "thumbnail_url": media.get('thumbnail_url', ''),
            "permalink": media.get('permalink', ''),
            "timestamp": media.get('timestamp'),
            "like_count": media.get('like_count', 0),
            "comments_count": media.get('comments_count', 0)
        }
