"""
Instagram Basic Display API Client - Works with localhost!
"""
import os
import logging
from typing import Dict, Any, List
import httpx
from urllib.parse import urlencode

logger = logging.getLogger(__name__)


class InstagramBasicClient:
    """Instagram Basic Display API - Allows localhost for OAuth"""
    
    API_BASE = "https://api.instagram.com"
    GRAPH_BASE = "https://graph.instagram.com"
    AUTH_URL = "https://api.instagram.com/oauth/authorize"
    TOKEN_URL = "https://api.instagram.com/oauth/access_token"
    
    SCOPES = ['user_profile', 'user_media']
    
    def __init__(self):
        self.app_id = os.getenv("INSTAGRAM_APP_ID")
        self.app_secret = os.getenv("INSTAGRAM_APP_SECRET")
        self.redirect_uri = os.getenv("INSTAGRAM_REDIRECT_URI")
        
        if not all([self.app_id, self.app_secret, self.redirect_uri]):
            logger.warning("⚠️  Instagram Basic Display not configured")
    
    def get_authorization_url(self, state: str = None) -> str:
        """Generate OAuth URL - WORKS WITH LOCALHOST!"""
        params = {
            'client_id': self.app_id,
            'redirect_uri': self.redirect_uri,
            'scope': ','.join(self.SCOPES),
            'response_type': 'code'
        }
        
        if state:
            params['state'] = state
        
        return f"{self.AUTH_URL}?{urlencode(params)}"
    
    async def exchange_code_for_token(self, code: str) -> Dict[str, Any]:
        """Exchange code for token"""
        data = {
            'client_id': self.app_id,
            'client_secret': self.app_secret,
            'grant_type': 'authorization_code',
            'redirect_uri': self.redirect_uri,
            'code': code
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(self.TOKEN_URL, data=data)
            
            if response.status_code != 200:
                error = response.text
                logger.error(f"❌ Token exchange failed: {error}")
                raise ValueError(f"Failed to get token: {error}")
            
            token_data = response.json()
            
            # Get long-lived token (60 days)
            try:
                long_lived = await self.get_long_lived_token(token_data['access_token'])
                token_data.update(long_lived)
            except Exception as e:
                logger.warning(f"Could not get long-lived token: {e}")
            
            return token_data
    
    async def get_long_lived_token(self, short_token: str) -> Dict[str, Any]:
        """Convert to 60-day token"""
        params = {
            'grant_type': 'ig_exchange_token',
            'client_secret': self.app_secret,
            'access_token': short_token
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{self.GRAPH_BASE}/access_token", params=params)
            response.raise_for_status()
            return response.json()
    
    async def get_user_profile(self, access_token: str) -> Dict[str, Any]:
        """Get user profile"""
        params = {
            'fields': 'id,username,account_type,media_count',
            'access_token': access_token
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{self.GRAPH_BASE}/me", params=params)
            response.raise_for_status()
            return response.json()
