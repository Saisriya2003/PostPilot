"""
TikTok integration for OAuth authentication and video upload
"""
import os
import logging
from typing import Optional, Dict, Any, List
import httpx
from urllib.parse import urlencode
import hashlib
import secrets

logger = logging.getLogger(__name__)


class TikTokClient:
    """TikTok API client for authentication and video operations"""
    
    API_BASE = "https://open.tiktokapis.com/v2"
    AUTH_URL = "https://www.tiktok.com/v2/auth/authorize"
    TOKEN_URL = "https://open.tiktokapis.com/v2/oauth/token/"
    
    SCOPES = [
        'user.info.basic',
        'video.upload',
        'video.publish',
        'video.list'
    ]
    
    def __init__(self):
        self.client_key = os.getenv("TIKTOK_CLIENT_KEY")
        self.client_secret = os.getenv("TIKTOK_CLIENT_SECRET")
        self.redirect_uri = os.getenv("TIKTOK_REDIRECT_URI")
        
        if not all([self.client_key, self.client_secret, self.redirect_uri]):
            logger.warning("⚠️  TikTok credentials not configured in environment variables")
            # Don't raise error - allow other platforms to work
    
    def _check_credentials(self):
        """Check if credentials are configured before making API calls"""
        if not all([self.client_key, self.client_secret, self.redirect_uri]):
            raise ValueError(
                "❌ Missing TikTok credentials! "
                "Please set TIKTOK_CLIENT_KEY, TIKTOK_CLIENT_SECRET, TIKTOK_REDIRECT_URI in .env"
            )
    
    def _generate_code_verifier(self) -> str:
        """Generate PKCE code verifier"""
        import base64
        return base64.urlsafe_b64encode(secrets.token_bytes(32)).decode('utf-8').rstrip('=')
    
    def _generate_code_challenge(self, verifier: str) -> str:
        """Generate PKCE code challenge from verifier"""
        import base64
        digest = hashlib.sha256(verifier.encode('utf-8')).digest()
        return base64.urlsafe_b64encode(digest).decode('utf-8').rstrip('=')
    
    def get_authorization_url(self, state: str = None) -> tuple[str, str]:
        """
        Generate OAuth authorization URL with PKCE
        
        Args:
            state: Optional state parameter for CSRF protection
            
        Returns:
            Tuple of (authorization URL, code_verifier)
        """
        code_verifier = self._generate_code_verifier()
        code_challenge = self._generate_code_challenge(code_verifier)
        
        params = {
            'client_key': self.client_key,
            'scope': ','.join(self.SCOPES),
            'response_type': 'code',
            'redirect_uri': self.redirect_uri,
            'code_challenge': code_challenge,
            'code_challenge_method': 'S256'
        }
        
        if state:
            params['state'] = state
        
        auth_url = f"{self.AUTH_URL}?{urlencode(params)}"
        logger.info(f"Generated TikTok authorization URL")
        return auth_url, code_verifier
    
    async def exchange_code_for_token(self, code: str, code_verifier: str) -> Dict[str, Any]:
        """
        Exchange authorization code for access token
        
        Args:
            code: Authorization code from OAuth callback
            code_verifier: PKCE code verifier
            
        Returns:
            Token information including access_token and refresh_token
        """
        headers = {
            'Content-Type': 'application/x-www-form-urlencoded',
            'Cache-Control': 'no-cache'
        }
        
        data = {
            'client_key': self.client_key,
            'client_secret': self.client_secret,
            'code': code,
            'code_verifier': code_verifier,
            'grant_type': 'authorization_code',
            'redirect_uri': self.redirect_uri
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.TOKEN_URL,
                    headers=headers,
                    data=data
                )
                response.raise_for_status()
                token_data = response.json()
                
                if token_data.get('error'):
                    raise ValueError(f"Token exchange failed: {token_data['error']}")
                
                logger.info("Successfully exchanged code for TikTok token")
                return {
                    "access_token": token_data['data']['access_token'],
                    "refresh_token": token_data['data'].get('refresh_token'),
                    "expires_in": token_data['data']['expires_in'],
                    "open_id": token_data['data']['open_id'],
                    "scope": token_data['data']['scope']
                }
                
        except httpx.HTTPError as e:
            logger.error(f"Failed to exchange code for token: {e}")
            raise
    
    async def refresh_access_token(self, refresh_token: str) -> Dict[str, Any]:
        """
        Refresh expired access token
        
        Args:
            refresh_token: Refresh token
            
        Returns:
            New token information
        """
        headers = {
            'Content-Type': 'application/x-www-form-urlencoded'
        }
        
        data = {
            'client_key': self.client_key,
            'client_secret': self.client_secret,
            'grant_type': 'refresh_token',
            'refresh_token': refresh_token
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.TOKEN_URL,
                    headers=headers,
                    data=data
                )
                response.raise_for_status()
                token_data = response.json()
                
                logger.info("Successfully refreshed TikTok token")
                return {
                    "access_token": token_data['data']['access_token'],
                    "refresh_token": token_data['data'].get('refresh_token'),
                    "expires_in": token_data['data']['expires_in']
                }
                
        except httpx.HTTPError as e:
            logger.error(f"Failed to refresh token: {e}")
            raise
    
    async def get_user_info(self, access_token: str, open_id: str) -> Dict[str, Any]:
        """
        Get authenticated user's profile information
        
        Args:
            access_token: Valid access token
            open_id: User's OpenID
            
        Returns:
            User profile information
        """
        headers = {
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json'
        }
        
        data = {
            'fields': ['open_id', 'union_id', 'avatar_url', 'display_name', 'follower_count', 'following_count', 'likes_count', 'video_count']
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.API_BASE}/user/info/",
                    headers=headers,
                    json=data,
                    params={'open_id': open_id}
                )
                response.raise_for_status()
                result = response.json()
                
                if result.get('error'):
                    raise ValueError(f"Failed to get user info: {result['error']}")
                
                user_data = result['data']['user']
                
                return {
                    "open_id": user_data['open_id'],
                    "union_id": user_data.get('union_id'),
                    "username": user_data['display_name'],
                    "avatar_url": user_data.get('avatar_url'),
                    "follower_count": user_data.get('follower_count', 0),
                    "following_count": user_data.get('following_count', 0),
                    "likes_count": user_data.get('likes_count', 0),
                    "video_count": user_data.get('video_count', 0)
                }
                
        except httpx.HTTPError as e:
            logger.error(f"Failed to get user info: {e}")
            raise
    
    async def initialize_video_upload(
        self,
        access_token: str,
        open_id: str,
        video_size: int
    ) -> Dict[str, Any]:
        """
        Initialize video upload to get upload URL
        
        Args:
            access_token: Valid access token
            open_id: User's OpenID
            video_size: Video file size in bytes
            
        Returns:
            Upload URL and upload token
        """
        headers = {
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json'
        }
        
        data = {
            'source_info': {
                'source': 'FILE_UPLOAD',
                'video_size': video_size
            }
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.API_BASE}/post/publish/video/init/",
                    headers=headers,
                    json=data,
                    params={'open_id': open_id}
                )
                response.raise_for_status()
                result = response.json()
                
                if result.get('error'):
                    raise ValueError(f"Failed to initialize upload: {result['error']}")
                
                upload_data = result['data']
                logger.info(f"TikTok upload initialized: {upload_data['publish_id']}")
                
                return {
                    "publish_id": upload_data['publish_id'],
                    "upload_url": upload_data['upload_url']
                }
                
        except httpx.HTTPError as e:
            logger.error(f"Failed to initialize upload: {e}")
            raise
    
    async def upload_video_file(
        self,
        upload_url: str,
        video_data: bytes
    ) -> bool:
        """
        Upload video file to TikTok
        
        Args:
            upload_url: Upload URL from initialization
            video_data: Binary video data
            
        Returns:
            True if uploaded successfully
        """
        headers = {
            'Content-Type': 'video/mp4',
            'Content-Length': str(len(video_data))
        }
        
        try:
            async with httpx.AsyncClient(timeout=300.0) as client:
                response = await client.put(
                    upload_url,
                    content=video_data,
                    headers=headers
                )
                response.raise_for_status()
                logger.info("Video uploaded to TikTok successfully")
                return True
                
        except httpx.HTTPError as e:
            logger.error(f"Failed to upload video: {e}")
            raise
    
    async def publish_video(
        self,
        access_token: str,
        open_id: str,
        publish_id: str,
        title: str,
        privacy_level: str = "PUBLIC_TO_EVERYONE",  # PUBLIC_TO_EVERYONE, MUTUAL_FOLLOW_FRIENDS, SELF_ONLY
        disable_comment: bool = False,
        disable_duet: bool = False,
        disable_stitch: bool = False
    ) -> Dict[str, Any]:
        """
        Publish uploaded video
        
        Args:
            access_token: Valid access token
            open_id: User's OpenID
            publish_id: Publish ID from initialization
            title: Video title (caption with hashtags)
            privacy_level: Video privacy setting
            disable_comment: Disable comments
            disable_duet: Disable duets
            disable_stitch: Disable stitches
            
        Returns:
            Published video information
        """
        headers = {
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json'
        }
        
        data = {
            'post_info': {
                'title': title[:150],  # TikTok limit
                'privacy_level': privacy_level,
                'disable_comment': disable_comment,
                'disable_duet': disable_duet,
                'disable_stitch': disable_stitch
            },
            'source_info': {
                'source': 'FILE_UPLOAD',
                'publish_id': publish_id
            }
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.API_BASE}/post/publish/video/",
                    headers=headers,
                    json=data,
                    params={'open_id': open_id}
                )
                response.raise_for_status()
                result = response.json()
                
                if result.get('error'):
                    raise ValueError(f"Failed to publish video: {result['error']}")
                
                logger.info("TikTok video published successfully")
                
                return {
                    "publish_id": publish_id,
                    "status": "published"
                }
                
        except httpx.HTTPError as e:
            logger.error(f"Failed to publish video: {e}")
            raise
    
    async def upload_and_publish_video(
        self,
        access_token: str,
        open_id: str,
        video_data: bytes,
        title: str,
        privacy_level: str = "PUBLIC_TO_EVERYONE"
    ) -> Dict[str, Any]:
        """
        Complete video upload and publish flow
        
        Args:
            access_token: Valid access token
            open_id: User's OpenID
            video_data: Binary video data
            title: Video title with hashtags
            privacy_level: Privacy setting
            
        Returns:
            Published video information
        """
        # Step 1: Initialize upload
        init_result = await self.initialize_video_upload(
            access_token=access_token,
            open_id=open_id,
            video_size=len(video_data)
        )
        
        # Step 2: Upload video
        await self.upload_video_file(
            upload_url=init_result['upload_url'],
            video_data=video_data
        )
        
        # Step 3: Publish video
        publish_result = await self.publish_video(
            access_token=access_token,
            open_id=open_id,
            publish_id=init_result['publish_id'],
            title=title,
            privacy_level=privacy_level
        )
        
        return publish_result
    
    async def get_video_list(
        self,
        access_token: str,
        open_id: str,
        max_count: int = 20
    ) -> List[Dict[str, Any]]:
        """
        Get user's video list
        
        Args:
            access_token: Valid access token
            open_id: User's OpenID
            max_count: Maximum number of videos to return
            
        Returns:
            List of videos
        """
        headers = {
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json'
        }
        
        data = {
            'max_count': max_count
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.API_BASE}/video/list/",
                    headers=headers,
                    json=data,
                    params={'open_id': open_id}
                )
                response.raise_for_status()
                result = response.json()
                
                if result.get('error'):
                    raise ValueError(f"Failed to get video list: {result['error']}")
                
                return result['data']['videos']
                
        except httpx.HTTPError as e:
            logger.error(f"Failed to get video list: {e}")
            return []
