"""
Meta (Instagram/Facebook) integration for OAuth authentication and posting
"""
import os
import logging
from typing import Optional, Dict, Any, List
import httpx
from urllib.parse import urlencode

logger = logging.getLogger(__name__)


class MetaClient:
    """Meta Graph API client for Instagram and Facebook operations"""
    
    API_BASE = "https://graph.facebook.com/v18.0"
    AUTH_URL = "https://www.facebook.com/v18.0/dialog/oauth"
    TOKEN_URL = "https://graph.facebook.com/v18.0/oauth/access_token"
    
    # Platform-specific OAuth scopes
    FACEBOOK_SCOPES = [
        "pages_show_list",
        "pages_read_engagement",
        "pages_manage_posts",
        "public_profile",
    ]
    INSTAGRAM_SCOPES = [
    "instagram_basic",
    "instagram_content_publish",
    "pages_show_list",
    "pages_read_engagement",
    "business_management",
    ]
    # Backward-compatible union used when platform is unspecified
    SCOPES = list(dict.fromkeys(INSTAGRAM_SCOPES + FACEBOOK_SCOPES))
    
    def __init__(self, platform: str = "facebook"):
        """
        Load credentials for the requested Meta platform.

        Instagram prefers INSTAGRAM_APP_ID / INSTAGRAM_APP_SECRET / INSTAGRAM_REDIRECT_URI
        and falls back to META_* (same Meta app) when Instagram-specific vars are unset.
        Facebook prefers FACEBOOK_* then META_*.
        """
        self.platform = (platform or "facebook").lower()
        if self.platform == "instagram":
            self.app_id = os.getenv("INSTAGRAM_APP_ID") or os.getenv("META_APP_ID")
            self.app_secret = os.getenv("INSTAGRAM_APP_SECRET") or os.getenv("META_APP_SECRET")
            self.redirect_uri = (
                os.getenv("INSTAGRAM_REDIRECT_URI")
                or os.getenv("META_REDIRECT_URI")
            )
            self.SCOPES = list(self.INSTAGRAM_SCOPES)
        else:
            self.app_id = os.getenv("FACEBOOK_APP_ID") or os.getenv("META_APP_ID")
            self.app_secret = os.getenv("FACEBOOK_APP_SECRET") or os.getenv("META_APP_SECRET")
            self.redirect_uri = (
                os.getenv("FACEBOOK_REDIRECT_URI")
                or os.getenv("META_REDIRECT_URI")
            )
            self.SCOPES = list(self.FACEBOOK_SCOPES)
        
        if not all([self.app_id, self.app_secret, self.redirect_uri]):
            logger.warning(
                "⚠️  Meta credentials not configured for platform=%s "
                "(set INSTAGRAM_*/FACEBOOK_*/META_* in .env)",
                self.platform,
            )
    
    def _check_credentials(self):
        """Check if credentials are configured before making API calls"""
        if not all([self.app_id, self.app_secret, self.redirect_uri]):
            label = "INSTAGRAM_APP_ID / META_APP_ID" if self.platform == "instagram" else "FACEBOOK_APP_ID / META_APP_ID"
            raise ValueError(
                f"❌ Missing Meta credentials for {self.platform}! "
                f"Please set {label} (and matching secret/redirect) in .env"
            )
    
    def get_authorization_url(self, state: str = None, rerequest: bool = True) -> str:
        """
        Generate OAuth authorization URL
        
        Args:
            state: Optional state parameter for CSRF protection
            rerequest: Force Meta to re-ask declined permissions (needed for pages_read_engagement)
            
        Returns:
            Authorization URL for user to visit
        """
        self._check_credentials()  # Check credentials when actually used
        
        params = {
            'client_id': self.app_id,
            'redirect_uri': self.redirect_uri,
            'scope': ','.join(self.SCOPES),
            'response_type': 'code',
        }
        # Without this, Meta silently skips previously declined permissions
        if rerequest:
            params['auth_type'] = 'rerequest'
        
        if state:
            params['state'] = state
        
        auth_url = f"{self.AUTH_URL}?{urlencode(params)}"
        logger.info(
            "Generated Meta authorization URL for platform=%s scopes=%s rerequest=%s",
            self.platform,
            ",".join(self.SCOPES),
            rerequest,
        )
        return auth_url
    
    async def exchange_code_for_token(self, code: str) -> Dict[str, Any]:
        """
        Exchange authorization code for access token
        
        Args:
            code: Authorization code from OAuth callback
            
        Returns:
            Token information including access_token
        """
        params = {
            'client_id': self.app_id,
            'client_secret': self.app_secret,
            'redirect_uri': self.redirect_uri,
            'code': code
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    self.TOKEN_URL,
                    params=params
                )
                response.raise_for_status()
                token_data = response.json()
                
                # Exchange for long-lived token
                long_lived_token = await self.get_long_lived_token(token_data['access_token'])
                
                logger.info("Successfully exchanged code for Meta token")
                return long_lived_token
                
        except httpx.HTTPError as e:
            logger.error(f"Failed to exchange code for token: {e}")
            raise
    
    async def get_long_lived_token(self, short_lived_token: str) -> Dict[str, Any]:
        """
        Exchange short-lived token for long-lived token (60 days)
        
        Args:
            short_lived_token: Short-lived access token
            
        Returns:
            Long-lived token information
        """
        params = {
            'grant_type': 'fb_exchange_token',
            'client_id': self.app_id,
            'client_secret': self.app_secret,
            'fb_exchange_token': short_lived_token
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    self.TOKEN_URL,
                    params=params
                )
                response.raise_for_status()
                return response.json()
                
        except httpx.HTTPError as e:
            logger.error(f"Failed to get long-lived token: {e}")
            raise
    
    async def get_user_pages(self, access_token: str) -> List[Dict[str, Any]]:
        """
        Get Facebook pages managed by the user
        
        Args:
            access_token: Valid access token
            
        Returns:
            List of Facebook pages
        """
        params = {
            'access_token': access_token,
            'fields': 'id,name,access_token,category,tasks,picture{url},fan_count,followers_count'
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.API_BASE}/me/accounts",
                    params=params
                )
                response.raise_for_status()
                data = response.json()
                
                pages = data.get('data', [])
                logger.info(f"📄 Retrieved {len(pages)} Facebook pages from API")
                logger.debug(f"Pages data: {pages}")
                
                return pages
                
        except httpx.HTTPError as e:
            logger.error(f"❌ Failed to get user pages: {e}")
            logger.error(f"Response: {e.response.text if hasattr(e, 'response') else 'No response'}")
            raise
    
    async def get_instagram_account(self, page_id: str, page_access_token: str) -> Dict[str, Any]:
        """
        Get Instagram Business Account connected to a Facebook Page
        
        Args:
            page_id: Facebook Page ID
            page_access_token: Page access token
            
        Returns:
            Instagram account information
        """
        params = {
            'fields': 'instagram_business_account',
            'access_token': page_access_token
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.API_BASE}/{page_id}",
                    params=params
                )
                response.raise_for_status()
                data = response.json()
                
                ig_account_id = data.get('instagram_business_account', {}).get('id')
                
                if not ig_account_id:
                    raise ValueError("No Instagram Business Account found")
                
                # Get Instagram account details
                ig_response = await client.get(
                    f"{self.API_BASE}/{ig_account_id}",
                    params={
                        'fields': 'username,name,profile_picture_url,followers_count,follows_count,media_count',
                        'access_token': page_access_token
                    }
                )
                ig_response.raise_for_status()
                ig_data = ig_response.json()
                
                return {
                    "account_id": ig_account_id,
                    "username": ig_data.get('username'),
                    "name": ig_data.get('name'),
                    "profile_picture": ig_data.get('profile_picture_url'),
                    "followers_count": ig_data.get('followers_count', 0),
                    "following_count": ig_data.get('follows_count', 0),
                    "media_count": ig_data.get('media_count', 0)
                }
                
        except httpx.HTTPError as e:
            logger.error(f"Failed to get Instagram account: {e}")
            raise
    
    async def get_all_instagram_accounts(self, user_access_token: str) -> List[Dict[str, Any]]:
        """
        Get all Instagram Business Accounts connected to any of the user's Facebook Pages
        """
        pages = await self.get_user_pages(user_access_token)
        ig_accounts = []
        for page in pages:
            page_id = page['id']
            page_access_token = page['access_token']
            try:
                ig_acct = await self.get_instagram_account(page_id, page_access_token)
                # Attach additional attributes for selection
                ig_acct["page_access_token"] = page_access_token
                ig_acct["facebook_page_name"] = page["name"]
                ig_accounts.append(ig_acct)
            except Exception as e:
                logger.debug(f"No Instagram account connected to page {page.get('name')} ({page_id}): {e}")
        return ig_accounts
    
    async def create_instagram_media_container(
        self,
        ig_account_id: str,
        access_token: str,
        image_url: str = None,
        video_url: str = None,
        caption: str = "",
        location_id: Optional[str] = None,
        is_carousel: bool = False,
        media_type: Optional[str] = None,
        share_to_feed: bool = True,
    ) -> str:
        """
        Create Instagram media container (first step of posting)
        
        Args:
            ig_account_id: Instagram Business Account ID
            access_token: Page access token
            image_url: Public URL of image
            video_url: Public URL of video
            caption: Post caption
            location_id: Optional location ID
            is_carousel: Whether this is part of a carousel
            media_type: IMAGE / REELS / STORIES / CAROUSEL
            share_to_feed: For REELS, also share to main feed
            
        Returns:
            Media container ID
        """
        data = {
            'access_token': access_token,
            'caption': caption[:2200]  # Instagram limit
        }
        
        if image_url:
            data['image_url'] = image_url
            if media_type:
                data['media_type'] = media_type
        elif video_url:
            # Meta deprecated media_type=VIDEO for feed posts; use REELS for video publishing
            data['video_url'] = video_url
            data['media_type'] = media_type or 'REELS'
            # Share Reel onto feed when publishing as Post/Reel feed content
            if data['media_type'] == 'REELS':
                data['share_to_feed'] = 'true' if share_to_feed else 'false'
        else:
            raise ValueError("Either image_url or video_url must be provided")
        
        if location_id:
            data['location_id'] = location_id
        
        if is_carousel:
            data['is_carousel_item'] = True
        
        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.post(
                    f"{self.API_BASE}/{ig_account_id}/media",
                    data=data
                )
                if response.status_code >= 400:
                    logger.error(f"Instagram media container error: {response.status_code} {response.text}")
                    response.raise_for_status()
                result = response.json()
                
                container_id = result['id']
                logger.info(f"Instagram media container created: {container_id} type={data.get('media_type')}")
                return container_id
                
        except httpx.HTTPError as e:
            logger.error(f"Failed to create media container: {e}")
            raise
    
    async def publish_instagram_media(
        self,
        ig_account_id: str,
        access_token: str,
        creation_id: str
    ) -> Dict[str, Any]:
        """
        Publish Instagram media container (second step of posting)
        
        Args:
            ig_account_id: Instagram Business Account ID
            access_token: Page access token
            creation_id: Media container ID
            
        Returns:
            Published media information
        """
        data = {
            'creation_id': creation_id,
            'access_token': access_token
        }

        last_error: Optional[Exception] = None
        async with httpx.AsyncClient(timeout=120.0) as client:
            for attempt in range(1, 4):
                try:
                    response = await client.post(
                        f"{self.API_BASE}/{ig_account_id}/media_publish",
                        data=data,
                    )
                    if response.status_code >= 400:
                        logger.error(
                            f"Instagram media_publish error: {response.status_code} {response.text}"
                        )
                        response.raise_for_status()

                    result = response.json()
                    media_id = result['id']
                    logger.info(f"Instagram media published: {media_id}")

                    return {
                        "media_id": media_id,
                        "instagram_url": f"https://www.instagram.com/p/{media_id}/"
                    }
                except (httpx.TimeoutException, httpx.HTTPError) as e:
                    last_error = e
                    detail = str(e) or type(e).__name__
                    logger.error(
                        f"Failed to publish media (attempt {attempt}/3): {detail}"
                    )
                    if attempt < 3:
                        import asyncio
                        await asyncio.sleep(3 * attempt)
                        continue
                    raise ValueError(
                        f"Instagram media_publish failed after retries: {detail}"
                    ) from e

        raise ValueError(f"Instagram media_publish failed: {last_error}")
    
    async def wait_for_instagram_container(
        self,
        container_id: str,
        access_token: str,
        timeout_seconds: int = 180,
        poll_interval: int = 5,
    ) -> str:
        """Poll Instagram media container until FINISHED (or ERROR/EXPIRED)."""
        import asyncio

        elapsed = 0
        last_status = "UNKNOWN"
        async with httpx.AsyncClient(timeout=30.0) as client:
            while elapsed <= timeout_seconds:
                response = await client.get(
                    f"{self.API_BASE}/{container_id}",
                    params={
                        "fields": "status_code,status",
                        "access_token": access_token,
                    },
                )
                if response.status_code >= 400:
                    logger.error(f"Container status check failed: {response.text}")
                    response.raise_for_status()

                data = response.json()
                last_status = data.get("status_code") or data.get("status") or "UNKNOWN"
                logger.info(f"Instagram container {container_id} status: {last_status}")

                if last_status == "FINISHED":
                    return last_status
                if last_status in ("ERROR", "EXPIRED"):
                    raise ValueError(
                        f"Instagram media container failed with status={last_status}: {data}"
                    )

                await asyncio.sleep(poll_interval)
                elapsed += poll_interval

        raise TimeoutError(
            f"Instagram media container {container_id} not ready after {timeout_seconds}s "
            f"(last_status={last_status})"
        )

    async def post_to_instagram(
        self,
        ig_account_id: str,
        access_token: str,
        image_url: str = None,
        video_url: str = None,
        caption: str = "",
        media_type: Optional[str] = None,
        share_to_feed: bool = True,
    ) -> Dict[str, Any]:
        """
        Complete Instagram post (create container + publish)
        
        Args:
            ig_account_id: Instagram Business Account ID
            access_token: Page access token
            image_url: Public URL of image
            video_url: Public URL of video
            caption: Post caption with hashtags
            media_type: IMAGE / REELS
            share_to_feed: For REELS, also share onto feed
            
        Returns:
            Published post information
        """
        # Step 1: Create container
        container_id = await self.create_instagram_media_container(
            ig_account_id=ig_account_id,
            access_token=access_token,
            image_url=image_url,
            video_url=video_url,
            caption=caption,
            media_type=media_type,
            share_to_feed=share_to_feed,
        )
        
        # Step 2: For videos/reels, wait until Meta finishes processing
        if video_url:
            await self.wait_for_instagram_container(
                container_id=container_id,
                access_token=access_token,
            )
        
        # Step 3: Publish
        result = await self.publish_instagram_media(
            ig_account_id=ig_account_id,
            access_token=access_token,
            creation_id=container_id
        )
        
        return result
    
    @staticmethod
    def _parse_facebook_error(response: httpx.Response) -> ValueError:
        """Parse Graph API JSON error response into a clean, sanitized ValueError."""
        try:
            data = response.json()
            if isinstance(data, dict) and "error" in data:
                err = data["error"]
                msg = err.get("message") if isinstance(err, dict) else str(err)
                return ValueError(f"Facebook publishing failed. Reason: {msg}")
        except Exception:
            pass
        return ValueError(f"Facebook publishing failed. Reason: HTTP {response.status_code} {response.reason_phrase}")


    async def post_to_facebook(
        self,
        page_id: str,
        access_token: str,
        message: str,
        link: Optional[str] = None,
        image_url: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Post to Facebook Page
        
        Args:
            page_id: Facebook Page ID
            access_token: Page access token
            message: Post message
            link: Optional link to share
            image_url: Optional image URL
            
        Returns:
            Post information
        """
        data = {
            'message': message,
            'access_token': access_token
        }
        
        if link:
            data['link'] = link
        
        if image_url:
            data['url'] = image_url
        
        try:
            async with httpx.AsyncClient() as client:
                endpoint = f"{self.API_BASE}/{page_id}/photos" if image_url else f"{self.API_BASE}/{page_id}/feed"
                
                response = await client.post(
                    endpoint,
                    data=data
                )
                if response.status_code >= 400:
                    logger.error(f"Facebook post error: {response.status_code} {response.text}")
                    raise self._parse_facebook_error(response)
                result = response.json()
                
                post_id = result.get('id')
                logger.info(f"Facebook post created: {post_id}")
                
                return {
                    "post_id": post_id,
                    "facebook_url": f"https://www.facebook.com/{post_id}"
                }
                
        except httpx.HTTPError as e:
            logger.error(f"Failed to post to Facebook: {e}")
            raise

    async def post_facebook_video(
        self,
        page_id: str,
        access_token: str,
        video_path: str,
        description: str = "",
        title: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Upload a local video file to a Facebook Page feed (does not need a public URL).
        """
        if not os.path.exists(video_path):
            raise ValueError(f"Video file not found: {video_path}")

        data = {
            "access_token": access_token,
            "description": (description or "")[:10000],
            "published": "true",
        }
        if title:
            data["title"] = title[:255]

        filename = os.path.basename(video_path)
        try:
            async with httpx.AsyncClient(timeout=600.0) as client:
                with open(video_path, "rb") as video_file:
                    files = {
                        "source": (filename, video_file, "video/mp4"),
                    }
                    response = await client.post(
                        f"{self.API_BASE}/{page_id}/videos",
                        data=data,
                        files=files,
                    )
                if response.status_code >= 400:
                    logger.error(
                        f"Facebook video upload error: {response.status_code} {response.text}"
                    )
                    raise self._parse_facebook_error(response)
                result = response.json()
                video_id = result.get("id")
                logger.info(f"Facebook video uploaded: {video_id}")
                return {
                    "post_id": video_id,
                    "facebook_url": f"https://www.facebook.com/{video_id}",
                }
        except httpx.HTTPError as e:
            logger.error(f"Failed to upload Facebook video: {e}")
            raise

    async def post_facebook_reel(
        self,
        page_id: str,
        access_token: str,
        video_path: str,
        description: str = "",
    ) -> Dict[str, Any]:
        """
        Publish a Facebook Reel from a local video file.
        Falls back to standard page video upload if Reels API is unavailable.
        """
        if not os.path.exists(video_path):
            raise ValueError(f"Video file not found: {video_path}")

        filename = os.path.basename(video_path)
        try:
            async with httpx.AsyncClient(timeout=600.0) as client:
                # Phase 1: start upload session
                start_resp = await client.post(
                    f"{self.API_BASE}/{page_id}/video_reels",
                    data={
                        "upload_phase": "start",
                        "access_token": access_token,
                    },
                )
                if start_resp.status_code >= 400:
                    logger.warning(
                        f"Facebook Reels start failed ({start_resp.status_code}): {start_resp.text}. "
                        "Falling back to feed video upload."
                    )
                    return await self.post_facebook_video(
                        page_id=page_id,
                        access_token=access_token,
                        video_path=video_path,
                        description=description,
                    )

                start_data = start_resp.json()
                video_id = start_data.get("video_id")
                upload_url = start_data.get("upload_url")
                if not video_id or not upload_url:
                    logger.warning(f"Unexpected Reels start response: {start_data}. Falling back.")
                    return await self.post_facebook_video(
                        page_id=page_id,
                        access_token=access_token,
                        video_path=video_path,
                        description=description,
                    )

                # Phase 2: upload binary to upload_url
                file_size = os.path.getsize(video_path)
                with open(video_path, "rb") as video_file:
                    upload_resp = await client.post(
                        upload_url,
                        headers={
                            "Authorization": f"OAuth {access_token}",
                            "offset": "0",
                            "file_size": str(file_size),
                            "Content-Type": "application/octet-stream",
                        },
                        content=video_file.read(),
                    )
                if upload_resp.status_code >= 400:
                    logger.error(
                        f"Facebook Reels binary upload failed: {upload_resp.status_code} {upload_resp.text}"
                    )
                    upload_resp.raise_for_status()

                # Phase 3: finish / publish
                finish_resp = await client.post(
                    f"{self.API_BASE}/{page_id}/video_reels",
                    data={
                        "upload_phase": "finish",
                        "video_id": video_id,
                        "video_state": "PUBLISHED",
                        "description": (description or "")[:10000],
                        "access_token": access_token,
                    },
                )
                if finish_resp.status_code >= 400:
                    logger.error(
                        f"Facebook Reels finish failed: {finish_resp.status_code} {finish_resp.text}"
                    )
                    finish_resp.raise_for_status()

                logger.info(f"Facebook Reel published: {video_id} ({filename})")
                return {
                    "post_id": video_id,
                    "facebook_url": f"https://www.facebook.com/reel/{video_id}",
                }
        except httpx.HTTPError as e:
            logger.error(f"Failed to publish Facebook Reel: {e}")
            raise
    
    async def get_instagram_media_insights(
        self,
        media_id: str,
        access_token: str
    ) -> Dict[str, Any]:
        """
        Get Instagram media insights/analytics
        
        Args:
            media_id: Instagram media ID
            access_token: Access token
            
        Returns:
            Media insights
        """
        params = {
            'metric': 'engagement,impressions,reach,saved,video_views',
            'access_token': access_token
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.API_BASE}/{media_id}/insights",
                    params=params
                )
                response.raise_for_status()
                data = response.json()
                
                insights = {}
                for item in data.get('data', []):
                    insights[item['name']] = item['values'][0]['value']
                
                return {
                    "media_id": media_id,
                    "engagement": insights.get('engagement', 0),
                    "impressions": insights.get('impressions', 0),
                    "reach": insights.get('reach', 0),
                    "saves": insights.get('saved', 0),
                    "video_views": insights.get('video_views', 0)
                }
                
        except httpx.HTTPError as e:
            logger.error(f"Failed to get media insights: {e}")
            return {
                "media_id": media_id,
                "engagement": 0,
                "impressions": 0,
                "reach": 0,
                "saves": 0,
                "video_views": 0
            }
