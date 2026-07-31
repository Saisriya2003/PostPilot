"""
LinkedIn integration for OAuth authentication and content publishing
"""
import os
import logging
from typing import Optional, Dict, Any, List
import httpx
from urllib.parse import urlencode

logger = logging.getLogger(__name__)


class LinkedInClient:
    """LinkedIn API client for authentication and content operations"""
    
    API_BASE = "https://api.linkedin.com/v2"
    AUTH_URL = "https://www.linkedin.com/oauth/v2/authorization"
    TOKEN_URL = "https://www.linkedin.com/oauth/v2/accessToken"
    
    SCOPES = [
        'openid',
        'profile',
        'email',
        'w_member_social',
    ]
    
    def __init__(self):
        self.client_id = os.getenv("LINKEDIN_CLIENT_ID")
        self.client_secret = os.getenv("LINKEDIN_CLIENT_SECRET")
        self.redirect_uri = os.getenv("LINKEDIN_REDIRECT_URI", "http://localhost:8000/api/v1/social-accounts/connect/callback")
        
        if not all([self.client_id, self.client_secret, self.redirect_uri]):
            logger.warning("⚠️  LinkedIn credentials not configured in environment variables")
            # Don't raise error - allow other platforms to work
    
    def _check_credentials(self):
        """Check if credentials are configured before making API calls"""
        if not all([self.client_id, self.client_secret, self.redirect_uri]):
            raise ValueError(
                "❌ Missing LinkedIn credentials! "
                "Please set LINKEDIN_CLIENT_ID, LINKEDIN_CLIENT_SECRET, LINKEDIN_REDIRECT_URI in .env"
            )
    
    def get_authorization_url(self, state: str = None) -> str:
        """
        Generate OAuth authorization URL
        
        Args:
            state: Optional state parameter for CSRF protection
            
        Returns:
            Authorization URL for user to visit
        """
        self._check_credentials()  # Check credentials when actually used
        
        params = {
            'response_type': 'code',
            'client_id': self.client_id,
            'redirect_uri': self.redirect_uri,
            'scope': ' '.join(self.SCOPES),
            # Force LinkedIn to show login / account choice (don't silently reuse session)
            'prompt': 'login',
        }
        
        if state:
            params['state'] = state
        
        auth_url = f"{self.AUTH_URL}?{urlencode(params)}"
        logger.info(f"Generated LinkedIn authorization URL")
        return auth_url
    
    async def exchange_code_for_token(self, code: str) -> Dict[str, Any]:
        """
        Exchange authorization code for access token
        
        Args:
            code: Authorization code from OAuth callback
            
        Returns:
            Token information including access_token and expires_in
        """
        data = {
            'grant_type': 'authorization_code',
            'code': code,
            'redirect_uri': self.redirect_uri,
            'client_id': self.client_id,
            'client_secret': self.client_secret
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.TOKEN_URL,
                    data=data,
                    headers={'Content-Type': 'application/x-www-form-urlencoded'}
                )
                response.raise_for_status()
                token_data = response.json()
                
                logger.info("Successfully exchanged code for LinkedIn token")
                return {
                    "access_token": token_data['access_token'],
                    "expires_in": token_data['expires_in'],
                    "scope": token_data.get('scope', '')
                }
                
        except httpx.HTTPError as e:
            logger.error(f"Failed to exchange code for token: {e}")
            raise
    
    async def get_user_info(self, access_token: str) -> Dict[str, Any]:
        """
        Get authenticated user's profile information
        """
        headers = {
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json'
        }
        
        try:
            async with httpx.AsyncClient() as client:
                # Use OpenID Connect userinfo endpoint (current LinkedIn API)
                profile_response = await client.get(
                    "https://api.linkedin.com/v2/userinfo",
                    headers=headers
                )
                profile_response.raise_for_status()
                profile = profile_response.json()
                
                user_id = profile.get('sub', '')
                first_name = profile.get('given_name', '')
                last_name = profile.get('family_name', '')
                email = profile.get('email', '')
                
                return {
                    "user_id": user_id,
                    "first_name": first_name,
                    "last_name": last_name,
                    "full_name": profile.get('name') or f"{first_name} {last_name}".strip(),
                    "email": email,
                    "profile_url": f"https://www.linkedin.com/in/{profile.get('vanityName', user_id)}"
                }
                
        except httpx.HTTPError as e:
            logger.error(f"Failed to get user info: {e}")
            raise
    
    async def create_text_post(
        self,
        access_token: str,
        user_id: str,
        text: str,
        visibility: str = "PUBLIC"  # PUBLIC, CONNECTIONS, LOGGED_IN
    ) -> Dict[str, Any]:
        """
        Create a text post on LinkedIn
        
        Args:
            access_token: Valid access token
            user_id: LinkedIn user ID (URN)
            text: Post content
            visibility: Post visibility (PUBLIC, CONNECTIONS, LOGGED_IN)
            
        Returns:
            Post creation response
        """
        headers = {
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json',
            'X-Restli-Protocol-Version': '2.0.0'
        }
        
        post_data = {
            "author": f"urn:li:person:{user_id}",
            "lifecycleState": "PUBLISHED",
            "specificContent": {
                "com.linkedin.ugc.ShareContent": {
                    "shareCommentary": {
                        "text": text[:3000]  # LinkedIn limit
                    },
                    "shareMediaCategory": "NONE"
                }
            },
            "visibility": {
                "com.linkedin.ugc.MemberNetworkVisibility": visibility
            }
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.API_BASE}/ugcPosts",
                    headers=headers,
                    json=post_data
                )
                response.raise_for_status()
                result = response.json()
                
                post_id = result.get('id', '')
                logger.info(f"LinkedIn text post created successfully: {post_id}")
                
                return {
                    "post_id": post_id,
                    "post_url": f"https://www.linkedin.com/feed/update/{post_id}",
                    "status": "published"
                }
                
        except httpx.HTTPError as e:
            logger.error(f"Failed to create LinkedIn post: {e}")
            raise
    
    async def create_image_post(
        self,
        access_token: str,
        user_id: str,
        text: str,
        image_url: str,
        visibility: str = "PUBLIC"
    ) -> Dict[str, Any]:
        """
        Create a post with an image on LinkedIn
        
        Args:
            access_token: Valid access token
            user_id: LinkedIn user ID (URN)
            text: Post content
            image_url: URL of the image
            visibility: Post visibility
            
        Returns:
            Post creation response
        """
        headers = {
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json',
            'X-Restli-Protocol-Version': '2.0.0'
        }
        
        post_data = {
            "author": f"urn:li:person:{user_id}",
            "lifecycleState": "PUBLISHED",
            "specificContent": {
                "com.linkedin.ugc.ShareContent": {
                    "shareCommentary": {
                        "text": text[:3000]
                    },
                    "shareMediaCategory": "IMAGE",
                    "media": [
                        {
                            "status": "READY",
                            "originalUrl": image_url,
                            "media": image_url
                        }
                    ]
                }
            },
            "visibility": {
                "com.linkedin.ugc.MemberNetworkVisibility": visibility
            }
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.API_BASE}/ugcPosts",
                    headers=headers,
                    json=post_data
                )
                response.raise_for_status()
                result = response.json()
                
                post_id = result.get('id', '')
                logger.info(f"LinkedIn image post created successfully: {post_id}")
                
                return {
                    "post_id": post_id,
                    "post_url": f"https://www.linkedin.com/feed/update/{post_id}",
                    "status": "published"
                }
                
        except httpx.HTTPError as e:
            logger.error(f"Failed to create LinkedIn image post: {e}")
            raise
    
    async def create_article_post(
        self,
        access_token: str,
        user_id: str,
        title: str,
        article_url: str,
        text: str = "",
        visibility: str = "PUBLIC"
    ) -> Dict[str, Any]:
        """
        Share an article on LinkedIn
        
        Args:
            access_token: Valid access token
            user_id: LinkedIn user ID (URN)
            title: Article title
            article_url: URL of the article
            text: Optional commentary
            visibility: Post visibility
            
        Returns:
            Post creation response
        """
        headers = {
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json',
            'X-Restli-Protocol-Version': '2.0.0'
        }
        
        post_data = {
            "author": f"urn:li:person:{user_id}",
            "lifecycleState": "PUBLISHED",
            "specificContent": {
                "com.linkedin.ugc.ShareContent": {
                    "shareCommentary": {
                        "text": text[:3000]
                    },
                    "shareMediaCategory": "ARTICLE",
                    "media": [
                        {
                            "status": "READY",
                            "originalUrl": article_url,
                            "title": {
                                "text": title
                            }
                        }
                    ]
                }
            },
            "visibility": {
                "com.linkedin.ugc.MemberNetworkVisibility": visibility
            }
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.API_BASE}/ugcPosts",
                    headers=headers,
                    json=post_data
                )
                response.raise_for_status()
                result = response.json()
                
                post_id = result.get('id', '')
                logger.info(f"LinkedIn article post created successfully: {post_id}")
                
                return {
                    "post_id": post_id,
                    "post_url": f"https://www.linkedin.com/feed/update/{post_id}",
                    "status": "published"
                }
                
        except httpx.HTTPError as e:
            logger.error(f"Failed to create LinkedIn article post: {e}")
            raise
    
    async def delete_post(self, access_token: str, post_id: str) -> bool:
        """
        Delete a LinkedIn post
        
        Args:
            access_token: Valid access token
            post_id: LinkedIn post ID (URN)
            
        Returns:
            True if deleted successfully
        """
        headers = {
            'Authorization': f'Bearer {access_token}',
            'X-Restli-Protocol-Version': '2.0.0'
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.delete(
                    f"{self.API_BASE}/ugcPosts/{post_id}",
                    headers=headers
                )
                response.raise_for_status()
                logger.info(f"LinkedIn post {post_id} deleted successfully")
                return True
                
        except httpx.HTTPError as e:
            logger.error(f"Failed to delete LinkedIn post: {e}")
            raise
    
    async def get_post_analytics(self, access_token: str, post_id: str) -> Dict[str, Any]:
        """
        Get analytics for a LinkedIn post
        
        Args:
            access_token: Valid access token
            post_id: LinkedIn post ID (URN)
            
        Returns:
            Post analytics data
        """
        headers = {
            'Authorization': f'Bearer {access_token}',
            'X-Restli-Protocol-Version': '2.0.0'
        }

        # socialActions expects encoded URN or share URN
        encoded_id = post_id.replace(":", "%3A") if post_id.startswith("urn:") else post_id
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(
                    f"{self.API_BASE}/socialActions/{encoded_id}",
                    headers=headers
                )
                if response.status_code >= 400:
                    logger.warning(
                        "LinkedIn socialActions failed for %s: %s",
                        post_id,
                        response.text[:300],
                    )
                    return {
                        "post_id": post_id,
                        "likes": 0,
                        "comments": 0,
                        "shares": 0,
                    }
                data = response.json()
                
                return {
                    "post_id": post_id,
                    "likes": data.get('likesSummary', {}).get('totalLikes', 0) or data.get('likesSummary', {}).get('aggregatedTotalLikes', 0) or 0,
                    "comments": data.get('commentsSummary', {}).get('totalFirstLevelComments', 0) or data.get('commentsSummary', {}).get('totalComments', 0) or 0,
                    "shares": data.get('sharesSummary', {}).get('totalShares', 0) or 0,
                }
                
        except httpx.HTTPError as e:
            logger.error(f"Failed to get post analytics: {e}")
            return {
                "post_id": post_id,
                "likes": 0,
                "comments": 0,
                "shares": 0
            }

    async def list_member_posts(
        self,
        access_token: str,
        user_id: str,
        count: int = 50,
    ) -> List[Dict[str, Any]]:
        """
        List recent UGC posts authored by the connected LinkedIn member.

        Tries the classic UGC authors query, then the newer Posts API.
        Returns an empty list when the token lacks read permissions.
        """
        headers = {
            "Authorization": f"Bearer {access_token}",
            "X-Restli-Protocol-Version": "2.0.0",
            "LinkedIn-Version": "202401",
        }
        person_urn = user_id if str(user_id).startswith("urn:") else f"urn:li:person:{user_id}"
        encoded_author = person_urn.replace(":", "%3A")
        posts: List[Dict[str, Any]] = []

        async with httpx.AsyncClient(timeout=45.0) as client:
            # Attempt 1: UGC Posts by authors
            try:
                ugc_url = (
                    f"{self.API_BASE}/ugcPosts"
                    f"?q=authors&authors=List({encoded_author})"
                    f"&count={min(50, max(1, count))}&sortBy=LAST_MODIFIED"
                )
                response = await client.get(ugc_url, headers=headers)
                if response.status_code < 400:
                    data = response.json()
                    elements = data.get("elements") or []
                    for item in elements:
                        posts.append(self._format_ugc_post(item))
                    if posts:
                        logger.info("LinkedIn UGC authors query returned %s posts", len(posts))
                        return posts[:count]
                else:
                    logger.warning(
                        "LinkedIn UGC authors query failed (%s): %s",
                        response.status_code,
                        response.text[:300],
                    )
            except Exception as e:
                logger.warning("LinkedIn UGC authors query error: %s", e)

            # Attempt 2: REST Posts API by author
            try:
                rest_headers = {
                    **headers,
                    "X-RestLi-Protocol-Version": "2.0.0",
                }
                rest_url = (
                    f"https://api.linkedin.com/rest/posts"
                    f"?author={encoded_author}&q=author&count={min(50, max(1, count))}"
                    f"&sortBy=LAST_MODIFIED"
                )
                response = await client.get(rest_url, headers=rest_headers)
                if response.status_code < 400:
                    data = response.json()
                    elements = data.get("elements") or []
                    for item in elements:
                        posts.append(self._format_rest_post(item))
                    if posts:
                        logger.info("LinkedIn REST posts query returned %s posts", len(posts))
                        return posts[:count]
                else:
                    logger.warning(
                        "LinkedIn REST posts query failed (%s): %s",
                        response.status_code,
                        response.text[:300],
                    )
            except Exception as e:
                logger.warning("LinkedIn REST posts query error: %s", e)

        return posts[:count]

    def _format_ugc_post(self, item: Dict[str, Any]) -> Dict[str, Any]:
        specific = item.get("specificContent") or {}
        share = specific.get("com.linkedin.ugc.ShareContent") or {}
        commentary = share.get("shareCommentary") or {}
        text = commentary.get("text") or ""
        created = item.get("created") or {}
        created_ms = created.get("time")
        created_iso = None
        if created_ms:
            try:
                from datetime import datetime, timezone
                created_iso = datetime.fromtimestamp(created_ms / 1000, tz=timezone.utc).isoformat()
            except Exception:
                created_iso = None
        post_id = item.get("id") or ""
        return {
            "id": post_id,
            "message": text,
            "created_time": created_iso,
            "permalink_url": f"https://www.linkedin.com/feed/update/{post_id}" if post_id else "",
            "full_picture": "",
            "status_type": share.get("shareMediaCategory") or "NONE",
            "like_count": 0,
            "comments_count": 0,
            "shares_count": 0,
            "total_engagement": 0,
        }

    def _format_rest_post(self, item: Dict[str, Any]) -> Dict[str, Any]:
        commentary = item.get("commentary") or ""
        if isinstance(commentary, dict):
            commentary = commentary.get("text") or ""
        post_id = item.get("id") or ""
        created_at = item.get("createdAt") or item.get("publishedAt")
        created_iso = None
        if isinstance(created_at, (int, float)):
            try:
                from datetime import datetime, timezone
                # LinkedIn may return ms or seconds
                ts = created_at / 1000 if created_at > 10_000_000_000 else created_at
                created_iso = datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()
            except Exception:
                created_iso = None
        elif isinstance(created_at, str):
            created_iso = created_at
        return {
            "id": post_id,
            "message": commentary,
            "created_time": created_iso,
            "permalink_url": f"https://www.linkedin.com/feed/update/{post_id}" if post_id else "",
            "full_picture": "",
            "status_type": (item.get("content") or {}).get("media", {}).get("id") and "IMAGE" or "NONE",
            "like_count": 0,
            "comments_count": 0,
            "shares_count": 0,
            "total_engagement": 0,
        }
