"""
Twitter/X integration for OAuth authentication and tweet posting
"""
import os
import logging
from typing import Optional, Dict, Any, List
import httpx
from urllib.parse import urlencode
import base64
import hashlib
import secrets

logger = logging.getLogger(__name__)


class TwitterClient:
    """Twitter/X API client for authentication and tweet operations"""
    
    API_BASE = "https://api.twitter.com/2"
    AUTH_URL = "https://twitter.com/i/oauth2/authorize"
    TOKEN_URL = "https://api.twitter.com/2/oauth2/token"
    UPLOAD_URL = "https://upload.twitter.com/1.1/media/upload.json"
    
    SCOPES = [
        'tweet.read',
        'tweet.write',
        'users.read',
        'offline.access'
    ]
    
    def __init__(self):
        self.client_id = os.getenv("TWITTER_API_KEY")
        self.client_secret = os.getenv("TWITTER_API_SECRET")
        self.redirect_uri = os.getenv("TWITTER_REDIRECT_URI")
        
        if not all([self.client_id, self.client_secret, self.redirect_uri]):
            logger.warning("⚠️  Twitter credentials not configured in environment variables")
            # Don't raise error - allow other platforms to work
    
    def _check_credentials(self):
        """Check if credentials are configured before making API calls"""
        if not all([self.client_id, self.client_secret, self.redirect_uri]):
            raise ValueError(
                "❌ Missing Twitter credentials! "
                "Please set TWITTER_API_KEY, TWITTER_API_SECRET, TWITTER_REDIRECT_URI in .env"
            )
    
    def _generate_code_verifier(self) -> str:
        """Generate PKCE code verifier"""
        return base64.urlsafe_b64encode(secrets.token_bytes(32)).decode('utf-8').rstrip('=')
    
    def _generate_code_challenge(self, verifier: str) -> str:
        """Generate PKCE code challenge from verifier"""
        digest = hashlib.sha256(verifier.encode('utf-8')).digest()
        return base64.urlsafe_b64encode(digest).decode('utf-8').rstrip('=')
    
    def get_authorization_url(self, state: str = None) -> tuple[str, str]:
        """
        Generate OAuth 2.0 authorization URL with PKCE
        
        Args:
            state: Optional state parameter for CSRF protection
            
        Returns:
            Tuple of (authorization URL, code_verifier)
        """
        self._check_credentials()  # Check credentials when actually used
        
        code_verifier = self._generate_code_verifier()
        code_challenge = self._generate_code_challenge(code_verifier)
        
        params = {
            'response_type': 'code',
            'client_id': self.client_id,
            'redirect_uri': self.redirect_uri,
            'scope': ' '.join(self.SCOPES),
            'code_challenge': code_challenge,
            'code_challenge_method': 'S256',
        }
        
        if state:
            params['state'] = state
        
        auth_url = f"{self.AUTH_URL}?{urlencode(params)}"
        logger.info(f"Generated Twitter authorization URL")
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
        data = {
            'grant_type': 'authorization_code',
            'code': code,
            'redirect_uri': self.redirect_uri,
            'code_verifier': code_verifier,
            'client_id': self.client_id
        }
        
        # Basic auth header
        credentials = f"{self.client_id}:{self.client_secret}"
        b64_credentials = base64.b64encode(credentials.encode()).decode()
        
        headers = {
            'Authorization': f'Basic {b64_credentials}',
            'Content-Type': 'application/x-www-form-urlencoded'
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.TOKEN_URL,
                    data=data,
                    headers=headers
                )
                response.raise_for_status()
                token_data = response.json()
                
                logger.info("Successfully exchanged code for Twitter token")
                return {
                    "access_token": token_data['access_token'],
                    "refresh_token": token_data.get('refresh_token'),
                    "expires_in": token_data.get('expires_in'),
                    "scope": token_data.get('scope', '')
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
        data = {
            'grant_type': 'refresh_token',
            'refresh_token': refresh_token,
            'client_id': self.client_id
        }
        
        credentials = f"{self.client_id}:{self.client_secret}"
        b64_credentials = base64.b64encode(credentials.encode()).decode()
        
        headers = {
            'Authorization': f'Basic {b64_credentials}',
            'Content-Type': 'application/x-www-form-urlencoded'
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.TOKEN_URL,
                    data=data,
                    headers=headers
                )
                response.raise_for_status()
                token_data = response.json()
                
                logger.info("Successfully refreshed Twitter token")
                return {
                    "access_token": token_data['access_token'],
                    "refresh_token": token_data.get('refresh_token'),
                    "expires_in": token_data.get('expires_in')
                }
                
        except httpx.HTTPError as e:
            logger.error(f"Failed to refresh token: {e}")
            raise
    
    async def get_user_info(self, access_token: str) -> Dict[str, Any]:
        """
        Get authenticated user's profile information
        
        Args:
            access_token: Valid access token
            
        Returns:
            User profile information
        """
        headers = {
            'Authorization': f'Bearer {access_token}'
        }
        
        params = {
            'user.fields': 'id,name,username,profile_image_url,public_metrics'
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.API_BASE}/users/me",
                    headers=headers,
                    params=params
                )
                response.raise_for_status()
                data = response.json()
                
                user = data['data']
                metrics = user.get('public_metrics', {})
                
                return {
                    "user_id": user['id'],
                    "username": user['username'],
                    "name": user['name'],
                    "profile_image": user.get('profile_image_url', ''),
                    "followers_count": metrics.get('followers_count', 0),
                    "following_count": metrics.get('following_count', 0),
                    "tweet_count": metrics.get('tweet_count', 0)
                }
                
        except httpx.HTTPError as e:
            logger.error(f"Failed to get user info: {e}")
            raise
    
    async def create_tweet(
        self,
        access_token: str,
        text: str,
        media_ids: Optional[List[str]] = None,
        reply_to_tweet_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create a tweet
        
        Args:
            access_token: Valid access token
            text: Tweet text (max 280 characters)
            media_ids: Optional list of uploaded media IDs
            reply_to_tweet_id: Optional tweet ID to reply to
            
        Returns:
            Tweet creation response
        """
        headers = {
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json'
        }
        
        tweet_data = {
            'text': text[:280]  # Twitter limit
        }
        
        if media_ids:
            tweet_data['media'] = {
                'media_ids': media_ids
            }
        
        if reply_to_tweet_id:
            tweet_data['reply'] = {
                'in_reply_to_tweet_id': reply_to_tweet_id
            }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.API_BASE}/tweets",
                    headers=headers,
                    json=tweet_data
                )
                response.raise_for_status()
                result = response.json()
                
                tweet_id = result['data']['id']
                tweet_url = f"https://twitter.com/i/web/status/{tweet_id}"
                
                logger.info(f"Tweet created successfully: {tweet_url}")
                
                return {
                    "tweet_id": tweet_id,
                    "tweet_url": tweet_url,
                    "text": result['data']['text']
                }
                
        except httpx.HTTPError as e:
            logger.error(f"Failed to create tweet: {e}")
            raise
    
    async def upload_media(
        self,
        access_token: str,
        media_data: bytes,
        media_type: str = "image/jpeg"
    ) -> str:
        """
        Upload media to Twitter
        
        Args:
            access_token: Valid access token
            media_data: Binary media data
            media_type: MIME type of media
            
        Returns:
            Media ID string
        """
        headers = {
            'Authorization': f'Bearer {access_token}'
        }
        
        files = {
            'media': ('media', media_data, media_type)
        }
        
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(
                    self.UPLOAD_URL,
                    headers=headers,
                    files=files
                )
                response.raise_for_status()
                result = response.json()
                
                media_id = result['media_id_string']
                logger.info(f"Media uploaded successfully: {media_id}")
                return media_id
                
        except httpx.HTTPError as e:
            logger.error(f"Failed to upload media: {e}")
            raise
    
    async def create_thread(
        self,
        access_token: str,
        tweets: List[str],
        media_ids_list: Optional[List[List[str]]] = None
    ) -> Dict[str, Any]:
        """
        Create a Twitter thread
        
        Args:
            access_token: Valid access token
            tweets: List of tweet texts
            media_ids_list: Optional list of media IDs for each tweet
            
        Returns:
            Thread information
        """
        thread_ids = []
        reply_to = None
        
        if not media_ids_list:
            media_ids_list = [None] * len(tweets)
        
        try:
            for i, (text, media_ids) in enumerate(zip(tweets, media_ids_list)):
                result = await self.create_tweet(
                    access_token=access_token,
                    text=text,
                    media_ids=media_ids,
                    reply_to_tweet_id=reply_to
                )
                
                thread_ids.append(result['tweet_id'])
                reply_to = result['tweet_id']
            
            first_tweet_url = f"https://twitter.com/i/web/status/{thread_ids[0]}"
            logger.info(f"Thread created successfully with {len(thread_ids)} tweets")
            
            return {
                "thread_ids": thread_ids,
                "first_tweet_url": first_tweet_url,
                "tweet_count": len(thread_ids)
            }
            
        except Exception as e:
            logger.error(f"Failed to create thread: {e}")
            raise
    
    async def delete_tweet(self, access_token: str, tweet_id: str) -> bool:
        """
        Delete a tweet
        
        Args:
            access_token: Valid access token
            tweet_id: Tweet ID to delete
            
        Returns:
            True if deleted successfully
        """
        headers = {
            'Authorization': f'Bearer {access_token}'
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.delete(
                    f"{self.API_BASE}/tweets/{tweet_id}",
                    headers=headers
                )
                response.raise_for_status()
                logger.info(f"Tweet {tweet_id} deleted successfully")
                return True
                
        except httpx.HTTPError as e:
            logger.error(f"Failed to delete tweet: {e}")
            raise
    
    async def get_tweet_analytics(self, access_token: str, tweet_id: str) -> Dict[str, Any]:
        """
        Get analytics for a tweet
        
        Args:
            access_token: Valid access token
            tweet_id: Tweet ID
            
        Returns:
            Tweet analytics data
        """
        headers = {
            'Authorization': f'Bearer {access_token}'
        }
        
        params = {
            'tweet.fields': 'public_metrics'
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.API_BASE}/tweets/{tweet_id}",
                    headers=headers,
                    params=params
                )
                response.raise_for_status()
                data = response.json()
                
                metrics = data['data'].get('public_metrics', {})
                
                return {
                    "tweet_id": tweet_id,
                    "retweets": metrics.get('retweet_count', 0),
                    "likes": metrics.get('like_count', 0),
                    "replies": metrics.get('reply_count', 0),
                    "quotes": metrics.get('quote_count', 0),
                    "impressions": metrics.get('impression_count', 0)
                }
                
        except httpx.HTTPError as e:
            logger.error(f"Failed to get tweet analytics: {e}")
            return {
                "tweet_id": tweet_id,
                "retweets": 0,
                "likes": 0,
                "replies": 0,
                "quotes": 0,
                "impressions": 0
            }
