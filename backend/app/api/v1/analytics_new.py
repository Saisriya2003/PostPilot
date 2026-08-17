"""
Enhanced Analytics API endpoints with real data from connected accounts
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional, Dict, Any, List
import logging
from datetime import datetime, timedelta, timezone
import asyncio

from app.database.connection import get_db
from app.models.base import SocialAccount, Platform, User, TeamMember, PlatformTypeEnum
from app.core import security
from app.services.analytics import YouTubeAnalyticsService, InstagramAnalyticsService, FacebookAnalyticsService

logger = logging.getLogger(__name__)
router = APIRouter()

# Simple in-memory cache (in production, use Redis)
analytics_cache: Dict[str, Dict[str, Any]] = {}
CACHE_TTL_SECONDS = 3600  # 1 hour
# Prevent concurrent Meta/YouTube fetches for the same cache key
_inflight_fetches: Dict[str, asyncio.Task] = {}


def get_cache_key(user_id: int, account_id: Optional[int] = None, cache_type: str = "overview") -> str:
    """Generate cache key"""
    if account_id:
        return f"{cache_type}_{user_id}_{account_id}"
    return f"{cache_type}_{user_id}"


def get_cached_data(cache_key: str) -> Optional[Dict[str, Any]]:
    """Get data from cache if not expired"""
    if cache_key in analytics_cache:
        cached = analytics_cache[cache_key]
        cached_time = datetime.fromisoformat(cached['cached_at'])
        # Normalize both sides to naive UTC for safe comparison
        if cached_time.tzinfo is not None:
            cached_time = cached_time.astimezone(timezone.utc).replace(tzinfo=None)
        now = datetime.utcnow()
        if now - cached_time < timedelta(seconds=CACHE_TTL_SECONDS):
            logger.info(f"Cache hit for {cache_key}")
            return cached['data']
        else:
            # Expired, remove from cache
            del analytics_cache[cache_key]
    return None


def set_cached_data(cache_key: str, data: Dict[str, Any]):
    """Store data in cache"""
    analytics_cache[cache_key] = {
        'data': data,
        'cached_at': datetime.utcnow().isoformat()
    }
    logger.info(f"Cached data for {cache_key}")


async def _coalesce_fetch(cache_key: str, producer):
    """
    If a fetch for cache_key is already running, wait for it instead of
    hammering Meta with duplicate requests (common when the UI double-fires).
    """
    existing = _inflight_fetches.get(cache_key)
    if existing and not existing.done():
        logger.info(f"Joining in-flight analytics fetch for {cache_key}")
        return await existing

    task = asyncio.create_task(producer())
    _inflight_fetches[cache_key] = task
    try:
        return await task
    finally:
        if _inflight_fetches.get(cache_key) is task:
            _inflight_fetches.pop(cache_key, None)


@router.get("/overview")
async def get_unified_overview(
    user_id: Optional[int] = Query(None, description="User ID"),
    force_refresh: bool = Query(False, description="Force refresh cached data"),
    current_user: Optional[User] = Depends(security.get_optional_current_user),
    db: Session = Depends(get_db)
):
    """
    Get unified overview of all connected social media accounts for current tenant
    """
    actor_id = current_user.id if isinstance(current_user, User) else (user_id or 1)
    try:
        # Check cache first
        cache_key = get_cache_key(actor_id, cache_type="overview")
        if not force_refresh:
            cached_data = get_cached_data(cache_key)
            if cached_data:
                return cached_data
        
        # Get all connected accounts for this user / tenant organization
        query = db.query(SocialAccount).join(Platform).filter(
            SocialAccount.is_connected == True,
            SocialAccount.deleted_at.is_(None)
        )
        if isinstance(current_user, User):
            if not current_user.is_superuser:
                membership = db.query(TeamMember).filter(
                    TeamMember.user_id == current_user.id,
                    TeamMember.status == "active"
                ).first()
                org_id = membership.organization_id if membership else None
                if org_id:
                    query = query.filter(SocialAccount.organization_id == org_id)
                else:
                    query = query.filter(SocialAccount.user_id == current_user.id)
        elif user_id:
            query = query.filter(SocialAccount.user_id == user_id)

        accounts = query.all()
        
        if not accounts:
            return {
                "total_followers": 0,
                "total_posts": 0,
                "total_engagement": 0,
                "connected_accounts_count": 0,
                "platforms": {},
                "message": "No connected accounts found"
            }
        
        # Initialize overview data
        overview = {
            "total_followers": 0,
            "total_posts": 0,
            "total_engagement": 0,
            "connected_accounts_count": len(accounts),
            "platforms": {}
        }
        
        # Fetch data from each platform
        for account in accounts:
            platform_type = account.platform.platform_type.value
            
            try:
                if platform_type == "youtube":
                    platform_data = await fetch_youtube_overview(account)
                elif platform_type == "instagram":
                    platform_data = await fetch_instagram_overview(account)
                elif platform_type == "facebook":
                    platform_data = await fetch_facebook_overview(account)
                elif platform_type == "linkedin":
                    platform_data = await fetch_linkedin_overview(account)
                else:
                    platform_data = {
                        "followers": account.followers_count or 0,
                        "posts": 0,
                        "engagement": 0,
                        "username": account.username or account.display_name or f"Account {account.id}",
                    }
                
                # Add to totals
                overview["total_followers"] += platform_data.get("followers", 0)
                overview["total_posts"] += platform_data.get("posts", 0)
                overview["total_engagement"] += platform_data.get("engagement", 0)
                
                # Store platform-specific data
                if platform_type not in overview["platforms"]:
                    overview["platforms"][platform_type] = []
                
                overview["platforms"][platform_type].append({
                    "account_id": account.id,
                    "username": account.username,
                    "display_name": account.display_name,
                    **platform_data
                })
                
            except Exception as e:
                logger.error(f"Failed to fetch data for {platform_type} account {account.id}: {e}")
                continue
        
        overview["last_updated"] = datetime.utcnow().isoformat()
        
        # Cache the result
        set_cached_data(cache_key, overview)
        
        return overview
        
    except Exception as e:
        logger.error(f"Failed to get unified overview: {e}")
        return {
            "total_followers": 0,
            "total_posts": 0,
            "total_engagement": 0,
            "connected_accounts_count": 0,
            "platforms": {},
            "status": "error",
            "message": str(e) or "Failed to load analytics overview"
        }


@router.get("/youtube/{account_id}")
async def get_youtube_analytics(
    account_id: int,
    force_refresh: bool = Query(False, description="Force refresh cached data"),
    db: Session = Depends(get_db)
):
    """
    Get detailed YouTube analytics for a specific account
    
    Returns: channel stats, videos, comments, engagement metrics
    """
    try:
        # Get account
        account = db.query(SocialAccount).filter(
            SocialAccount.id == account_id,
            SocialAccount.is_connected == True
        ).first()
        
        if not account:
            raise HTTPException(status_code=404, detail="Account not found or not connected")
        
        if account.platform.platform_type != PlatformTypeEnum.YOUTUBE:
            raise HTTPException(status_code=400, detail="Account is not a YouTube account")
        
        # Check cache
        cache_key = get_cache_key(account.user_id, account_id, "youtube")
        if not force_refresh:
            cached_data = get_cached_data(cache_key)
            if cached_data:
                return cached_data
        
        # Fetch YouTube analytics
        service = YouTubeAnalyticsService(
            access_token=account.access_token,
            refresh_token=account.refresh_token
        )
        
        analytics = service.get_comprehensive_analytics()
        
        # Cache the result
        set_cached_data(cache_key, analytics)
        
        return analytics
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get YouTube analytics for account {account_id}: {e}")
        return {
            "channel_info": {
                "title": account.display_name or account.username or "YouTube Channel",
                "subscriber_count": account.followers_count or 0,
                "video_count": 0,
                "view_count": 0,
                "thumbnail": account.avatar_url or ""
            },
            "recent_videos": [],
            "engagement_metrics": {
                "total_views": 0,
                "total_likes": 0,
                "total_comments": 0,
                "avg_views_per_video": 0,
                "avg_likes_per_video": 0,
                "video_count": 0
            },
            "permission_notice": "YouTube API credentials expired or offline. Reconnect account to refresh metrics.",
            "last_updated": datetime.utcnow().isoformat()
        }


@router.get("/instagram/{account_id}")
async def get_instagram_analytics(
    account_id: int,
    force_refresh: bool = Query(False, description="Force refresh cached data"),
    db: Session = Depends(get_db)
):
    """
    Get detailed Instagram analytics for a specific account
    
    Returns: profile stats, posts, comments, engagement metrics
    """
    try:
        # Get account
        account = db.query(SocialAccount).filter(
            SocialAccount.id == account_id,
            SocialAccount.is_connected == True
        ).first()
        
        if not account:
            raise HTTPException(status_code=404, detail="Account not found or not connected")
        
        if account.platform.platform_type != PlatformTypeEnum.INSTAGRAM:
            raise HTTPException(status_code=400, detail="Account is not an Instagram account")
        
        user_id = account.user_id
        # Check cache
        cache_key = get_cache_key(user_id, account_id, "instagram")
        if not force_refresh:
            cached_data = get_cached_data(cache_key)
            if cached_data:
                return cached_data
        
        access_token = account.access_token
        instagram_account_id = account.account_id

        async def _produce():
            service = InstagramAnalyticsService(
                access_token=access_token,
                instagram_account_id=instagram_account_id,
            )
            analytics = await service.get_comprehensive_analytics()
            set_cached_data(cache_key, analytics)
            return analytics

        return await _coalesce_fetch(cache_key, _produce)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get Instagram analytics for account {account_id}: {e}")
        try:
            for key, payload in list(analytics_cache.items()):
                if key.endswith(f"_{account_id}") and key.startswith("instagram_"):
                    if payload.get("data"):
                        logger.warning("Returning stale Instagram analytics cache after error")
                        return payload["data"]
        except Exception:
            pass
        return {
            "account_info": {
                "account_id": str(account_id),
                "username": account.username or "",
                "name": account.display_name or account.username or "Instagram Account",
                "profile_picture": account.avatar_url or "",
                "followers_count": account.followers_count or 0,
                "media_count": 0
            },
            "recent_media": [],
            "engagement_metrics": {
                "total_likes": 0,
                "total_comments": 0,
                "total_saved": 0,
                "total_shares": 0,
                "total_engagement": 0,
                "avg_engagement_per_post": 0,
                "media_count": 0
            },
            "account_insights": {},
            "permission_notice": "Instagram Graph API permissions or token expired. Reconnect account to refresh metrics.",
            "last_updated": datetime.utcnow().isoformat()
        }


@router.get("/facebook/{account_id}")
async def get_facebook_analytics(
    account_id: int,
    force_refresh: bool = Query(False, description="Force refresh cached data"),
    db: Session = Depends(get_db)
):
    """
    Get detailed Facebook analytics for a specific account
    
    Returns: page stats, posts, comments, engagement metrics
    """
    try:
        account = db.query(SocialAccount).filter(
            SocialAccount.id == account_id,
            SocialAccount.is_connected == True
        ).first()
        
        if not account:
            raise HTTPException(status_code=404, detail="Account not found or not connected")
        
        if account.platform.platform_type != PlatformTypeEnum.FACEBOOK:
            raise HTTPException(status_code=400, detail="Account is not a Facebook account")
        
        user_id = account.user_id
        cache_key = get_cache_key(user_id, account_id, "facebook")
        if not force_refresh:
            cached_data = get_cached_data(cache_key)
            if cached_data:
                return cached_data
        
        access_token = account.access_token
        page_id = account.account_id

        async def _produce():
            service = FacebookAnalyticsService(
                access_token=access_token,
                page_id=page_id,
            )
            analytics = await service.get_comprehensive_analytics()
            set_cached_data(cache_key, analytics)
            return analytics

        return await _coalesce_fetch(cache_key, _produce)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get Facebook analytics for account {account_id}: {e}")
        try:
            for key, payload in list(analytics_cache.items()):
                if key.endswith(f"_{account_id}") and key.startswith("facebook_"):
                    if payload.get("data"):
                        logger.warning("Returning stale Facebook analytics cache after error")
                        return payload["data"]
        except Exception:
            pass
        return {
            "account_info": {
                "account_id": str(account_id),
                "name": account.display_name or account.username or "Facebook Page",
                "username": account.username or "",
                "about": "",
                "category": "Social Page",
                "website": "",
                "link": "",
                "profile_picture": account.avatar_url or "",
                "followers_count": account.followers_count or 0,
                "fan_count": account.followers_count or 0
            },
            "recent_posts": [],
            "recent_comments": [],
            "engagement_metrics": {
                "total_likes": 0,
                "total_comments": 0,
                "total_shares": 0,
                "total_engagement": 0,
                "avg_engagement_per_post": 0,
                "post_count": 0
            },
            "page_insights": {},
            "permission_notice": "Facebook Graph API permissions or token expired. Reconnect account to refresh metrics.",
            "last_updated": datetime.utcnow().isoformat()
        }


@router.post("/refresh-cache")
async def refresh_analytics_cache(
    current_user: User = Depends(security.get_current_user),
    db: Session = Depends(get_db)
):
    """
    Clear cache and force refresh all analytics data for a user
    """
    try:
        user_id = current_user.id
        # Clear all cache entries for this user
        keys_to_delete = [key for key in analytics_cache.keys() if f"_{user_id}_" in key or key.endswith(f"_{user_id}")]
        for key in keys_to_delete:
            del analytics_cache[key]
        
        logger.info(f"Cleared {len(keys_to_delete)} cache entries for user {user_id}")
        
        return {
            "message": "Cache cleared successfully",
            "cleared_entries": len(keys_to_delete)
        }
        
    except Exception as e:
        logger.error(f"Failed to refresh cache: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Helper functions to fetch platform-specific overview data

async def fetch_youtube_overview(account: SocialAccount) -> Dict[str, Any]:
    """Fetch YouTube overview data"""
    try:
        service = YouTubeAnalyticsService(
            access_token=account.access_token,
            refresh_token=account.refresh_token
        )
        
        channel_stats = service.get_channel_stats()
        videos = service.get_all_videos(max_results=20)
        engagement = service.calculate_engagement_metrics(videos)
        
        return {
            "followers": channel_stats["subscriber_count"],
            "posts": channel_stats["video_count"],
            "engagement": engagement["total_likes"] + engagement["total_comments"],
            "total_views": channel_stats["view_count"],
            "channel_name": channel_stats["title"],
            "thumbnail": channel_stats["thumbnail"]
        }
    except Exception as e:
        logger.error(f"Failed to fetch YouTube overview for account {account.id}: {e}")
        return {"followers": 0, "posts": 0, "engagement": 0}


async def fetch_instagram_overview(account: SocialAccount) -> Dict[str, Any]:
    """Fetch Instagram overview data"""
    try:
        service = InstagramAnalyticsService(
            access_token=account.access_token,
            instagram_account_id=account.account_id
        )
        
        account_info = await service.get_account_info()
        media_posts = await service.get_all_media(limit=20)
        engagement = service.calculate_engagement_metrics(media_posts)
        
        return {
            "followers": account_info["followers_count"],
            "posts": account_info["media_count"],
            "engagement": engagement["total_engagement"],
            "total_likes": engagement["total_likes"],
            "total_comments": engagement["total_comments"],
            "username": account_info["username"],
            "profile_picture": account_info["profile_picture"]
        }
    except Exception as e:
        logger.error(f"Failed to fetch Instagram overview for account {account.id}: {e}")
        return {"followers": 0, "posts": 0, "engagement": 0}


async def fetch_facebook_overview(account: SocialAccount) -> Dict[str, Any]:
    """Fetch Facebook overview data"""
    try:
        service = FacebookAnalyticsService(
            access_token=account.access_token,
            page_id=account.account_id,
        )
        page_info = await service.get_page_info()
        posts = await service.get_all_posts(limit=20)
        engagement = service.calculate_engagement_metrics(posts)
        return {
            "followers": page_info.get("followers_count") or 0,
            "posts": engagement.get("post_count") or 0,
            "engagement": engagement.get("total_engagement") or 0,
            "total_likes": engagement.get("total_likes") or 0,
            "total_comments": engagement.get("total_comments") or 0,
            "username": page_info.get("username") or account.username,
            "profile_picture": page_info.get("profile_picture"),
        }
    except Exception as e:
        logger.error(f"Failed to fetch Facebook overview for account {account.id}: {e}")
        return {
            "followers": account.followers_count or 0,
            "posts": 0,
            "engagement": 0,
        }


async def fetch_linkedin_overview(account: SocialAccount) -> Dict[str, Any]:
    """Fetch LinkedIn overview data (with fallback to account metrics)"""
    return {
        "followers": account.followers_count or 0,
        "posts": 0,
        "engagement": 0,
        "username": account.username or account.display_name or f"LinkedIn Account",
    }
