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
        'r_liteprofile',
        'r_emailaddress',
        'w_member_social',
        'r_basicprofile',
        'rw_organization_admin'
    ]
    
    def __init__(self):
        self.client_id = os.getenv("LINKEDIN_CLIENT_ID")
        self.client_secret = os.getenv("LINKEDIN_CLIENT_SECRET")
        self.redirect_uri = os.getenv("LINKEDIN_REDIRECT_URI")
        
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
        
        Args:
            access_token: Valid access token
            
        Returns:
            User profile information
        """
        headers = {
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json'
        }
        
        try:
            async with httpx.AsyncClient() as client:
                # Get basic profile
                profile_response = await client.get(
                    f"{self.API_BASE}/me",
                    headers=headers
                )
                profile_response.raise_for_status()
                profile = profile_response.json()
                
                # Get email
                email_response = await client.get(
                    f"{self.API_BASE}/emailAddress?q=members&projection=(elements*(handle~))",
                    headers=headers
                )
                email_response.raise_for_status()
                email_data = email_response.json()
                
                email = None
                if 'elements' in email_data and len(email_data['elements']) > 0:
                    email = email_data['elements'][0]['handle~']['emailAddress']
                
                # Extract name
                first_name = profile.get('localizedFirstName', '')
                last_name = profile.get('localizedLastName', '')
                
                return {
                    "user_id": profile['id'],
                    "first_name": first_name,
                    "last_name": last_name,
                    "full_name": f"{first_name} {last_name}".strip(),
                    "email": email,
                    "profile_url": f"https://www.linkedin.com/in/{profile.get('vanityName', '')}"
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
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.API_BASE}/socialActions/{post_id}",
                    headers=headers
                )
                response.raise_for_status()
                data = response.json()
                
                return {
                    "post_id": post_id,
                    "likes": data.get('likesSummary', {}).get('totalLikes', 0),
                    "comments": data.get('commentsSummary', {}).get('totalComments', 0),
                    "shares": data.get('sharesSummary', {}).get('totalShares', 0)
                }
                
        except httpx.HTTPError as e:
            logger.error(f"Failed to get post analytics: {e}")
            # Return zeros if analytics unavailable
            return {
                "post_id": post_id,
                "likes": 0,
                "comments": 0,
                "shares": 0
            }
