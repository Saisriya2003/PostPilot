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
        "openid",
        "profile",
        "email",
        "w_member_social",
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
    
    USERINFO_URL = "https://api.linkedin.com/v2/userinfo"

    async def get_user_info(self, access_token: str) -> Dict[str, Any]:
        """
        Get authenticated user's profile information using OpenID Connect UserInfo endpoint
        
        Args:
            access_token: Valid access token
            
        Returns:
            User profile information dictionary containing user_id, full_name, username, email, avatar_url
        """
        headers = {
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json'
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    self.USERINFO_URL,
                    headers=headers
                )
                response.raise_for_status()
                userinfo = response.json()
                
                sub = userinfo.get("sub")
                if not sub:
                    logger.error("LinkedIn UserInfo response missing required 'sub' claim")
                    raise ValueError("LinkedIn UserInfo response missing required 'sub' claim")
                
                name = userinfo.get("name")
                given_name = userinfo.get("given_name", "")
                family_name = userinfo.get("family_name", "")
                
                if name and str(name).strip():
                    full_name = str(name).strip()
                elif given_name or family_name:
                    full_name = f"{given_name} {family_name}".strip()
                else:
                    full_name = "LinkedIn Member"

                email = userinfo.get("email")
                username = email or full_name or str(sub)
                picture = userinfo.get("picture")

                logger.info(f"Successfully retrieved LinkedIn OIDC user info for sub={sub}")
                return {
                    "user_id": str(sub),
                    "sub": str(sub),
                    "first_name": given_name,
                    "last_name": family_name,
                    "full_name": full_name,
                    "username": username,
                    "email": email,
                    "avatar_url": picture,
                    "profile_url": picture,
                    "raw_userinfo": userinfo
                }
                
        except httpx.HTTPStatusError as e:
            logger.warning(f"LinkedIn UserInfo HTTP status error: status={e.response.status_code}")
            raise
        except httpx.HTTPError as e:
            logger.error(f"Failed to get LinkedIn user info: {e}")
            raise
    
    async def get_organizations(self, access_token: str) -> List[Dict[str, Any]]:
        """
        Get organizations (Company Pages) where the user is an Administrator
        """
        headers = {
            'Authorization': f'Bearer {access_token}',
            'X-Restli-Protocol-Version': '2.0.0',
            'Content-Type': 'application/json'
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.API_BASE}/organizationAcls?q=roleAssignee",
                    headers=headers
                )
                if response.status_code >= 400:
                    logger.warning(f"Failed to fetch LinkedIn organization ACLs: {response.text}")
                    return []
                
                data = response.json()
                organizations = []
                
                for element in data.get("elements", []):
                    role = element.get("role")
                    state = element.get("state")
                    org_urn = element.get("organization")
                    
                    if role == "ADMINISTRATOR" and state == "APPROVED" and org_urn:
                        # Extract numeric ID
                        org_id = org_urn.split(":")[-1]
                        # Fetch org details
                        try:
                            org_info = await self.get_organization_info(access_token, org_id)
                            if org_info:
                                organizations.append(org_info)
                        except Exception as e:
                            logger.error(f"Failed to fetch details for organization {org_urn}: {e}")
                
                return organizations
                
        except Exception as e:
            logger.error(f"Failed to get LinkedIn organizations: {e}")
            return []

    async def get_organization_info(self, access_token: str, organization_id: str) -> Optional[Dict[str, Any]]:
        """
        Get details for a specific LinkedIn organization
        """
        headers = {
            'Authorization': f'Bearer {access_token}',
            'X-Restli-Protocol-Version': '2.0.0',
            'Content-Type': 'application/json'
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.API_BASE}/organizations/{organization_id}",
                    headers=headers
                )
                response.raise_for_status()
                data = response.json()
                
                return {
                    "organization_id": organization_id,
                    "urn": f"urn:li:organization:{organization_id}",
                    "name": data.get("localizedName") or data.get("name", {}).get("preferredLocale", {}).get("name", ""),
                    "vanity_name": data.get("vanityName"),
                    "followers_count": 0
                }
        except Exception as e:
            logger.error(f"Failed to get organization details for {organization_id}: {e}")
            return None
    
    @staticmethod
    def _parse_linkedin_error(response: httpx.Response) -> ValueError:
        """Parse LinkedIn REST / v2 API JSON error into a clean, sanitized ValueError."""
        try:
            data = response.json()
            if isinstance(data, dict):
                status = data.get("status") or response.status_code
                msg = data.get("message") or ""
                if status == 403 or "not enough permissions" in msg.lower() or "unauthorized" in msg.lower():
                    return ValueError(
                        "LinkedIn publishing failed. Reason: Not enough permissions to publish. "
                        "Reconnect your account after enabling Share on LinkedIn."
                    )
                if msg:
                    return ValueError(f"LinkedIn publishing failed. Reason: {msg}")
        except Exception:
            pass
        return ValueError(f"LinkedIn publishing failed. Reason: HTTP {response.status_code} {response.reason_phrase}")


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
        
        author_urn = f"urn:li:person:{user_id}" if not str(user_id).startswith("urn:li:") else str(user_id)
        post_data = {
            "author": author_urn,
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
                if response.status_code >= 400:
                    logger.error(f"LinkedIn text post error ({response.status_code}): {response.text}")
                    raise self._parse_linkedin_error(response)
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
        
        author_urn = f"urn:li:person:{user_id}" if not str(user_id).startswith("urn:li:") else str(user_id)
        post_data = {
            "author": author_urn,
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
                if response.status_code >= 400:
                    logger.error(f"LinkedIn image post error ({response.status_code}): {response.text}")
                    raise self._parse_linkedin_error(response)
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

    async def create_video_post(
        self,
        access_token: str,
        user_id: str,
        text: str,
        video_path: str,
        title: Optional[str] = None,
        visibility: str = "PUBLIC",
        timeout_seconds: int = 180,
        poll_interval: int = 3,
    ) -> Dict[str, Any]:
        """
        Publish a video post to LinkedIn using digitalmediaAsset pipeline.
        1. Register upload (POST /v2/assets?action=registerUpload)
        2. Extract uploadUrl and asset URN
        3. Upload binary file payload (PUT uploadUrl)
        4. Poll asset status (GET /v2/assets/{asset_id}) until AVAILABLE
        5. Create UGC Post (POST /v2/ugcPosts) referencing asset URN
        """
        import asyncio

        if not os.path.exists(video_path):
            raise ValueError(f"Video file not found: {video_path}")

        author_urn = f"urn:li:person:{user_id}" if not str(user_id).startswith("urn:li:") else str(user_id)
        headers = {
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json',
            'X-Restli-Protocol-Version': '2.0.0'
        }

        # Step 1: Register upload
        register_payload = {
            "registerUploadRequest": {
                "recipes": ["urn:li:digitalmediaRecipe:feedshare-video"],
                "owner": author_urn,
                "serviceRelationships": [
                    {
                        "relationshipType": "OWNER",
                        "identifier": "urn:li:userGeneratedContent"
                    }
                ]
            }
        }

        async with httpx.AsyncClient(timeout=600.0) as client:
            reg_resp = await client.post(
                f"{self.API_BASE}/assets?action=registerUpload",
                headers=headers,
                json=register_payload
            )
            if reg_resp.status_code >= 400:
                logger.error(f"LinkedIn registerUpload failed ({reg_resp.status_code}): {reg_resp.text}")
                raise self._parse_linkedin_error(reg_resp)

            reg_data = reg_resp.json()
            value = reg_data.get("value", {})
            asset_urn = value.get("asset")
            if not asset_urn:
                raise ValueError("LinkedIn registerUpload did not return an asset URN")

            upload_mech = value.get("uploadMechanism", {})
            media_upload_http = upload_mech.get("com.linkedin.digitalmedia.uploading.MediaUploadHttpRequest", {})
            upload_url = media_upload_http.get("uploadUrl")
            if not upload_url:
                raise ValueError("LinkedIn registerUpload did not return an uploadUrl")

            # Step 2: Upload binary video payload
            logger.info(f"Uploading LinkedIn video binary to asset {asset_urn}...")
            with open(video_path, "rb") as vf:
                video_bytes = vf.read()

            put_headers = {
                'Authorization': f'Bearer {access_token}',
                'Content-Type': 'application/octet-stream'
            }
            upload_resp = await client.put(upload_url, headers=put_headers, content=video_bytes)
            if upload_resp.status_code >= 400:
                logger.error(f"LinkedIn binary upload failed ({upload_resp.status_code}): {upload_resp.text}")
                raise self._parse_linkedin_error(upload_resp)

            # Step 3: Poll asset readiness
            asset_id = asset_urn.split(":")[-1]
            elapsed = 0
            asset_ready = False

            while elapsed < timeout_seconds:
                asset_resp = await client.get(
                    f"{self.API_BASE}/assets/{asset_id}",
                    headers=headers
                )
                if asset_resp.status_code == 200:
                    asset_data = asset_resp.json()
                    status = asset_data.get("status") or ""
                    recipes = asset_data.get("recipes", [])
                    recipe_status = recipes[0].get("status") if recipes else ""

                    if status in ("AVAILABLE", "READY") or recipe_status in ("AVAILABLE", "READY"):
                        asset_ready = True
                        break
                    elif status in ("FAILED", "CORRUPTED", "EXPIRED") or recipe_status in ("FAILED", "CORRUPTED", "EXPIRED"):
                        raise ValueError(f"LinkedIn video asset processing failed with status '{status or recipe_status}'")

                await asyncio.sleep(poll_interval)
                elapsed += poll_interval

            if not asset_ready:
                logger.warning(f"LinkedIn asset polling timed out after {timeout_seconds}s for asset {asset_urn}; attempting post creation")

            # Step 4: Create UGC Post referencing video asset URN
            post_payload = {
                "author": author_urn,
                "lifecycleState": "PUBLISHED",
                "specificContent": {
                    "com.linkedin.ugc.ShareContent": {
                        "shareCommentary": {
                            "text": text[:3000]
                        },
                        "shareMediaCategory": "VIDEO",
                        "media": [
                            {
                                "status": "READY",
                                "media": asset_urn,
                                "title": {
                                    "text": (title or "Video Post")[:200]
                                }
                            }
                        ]
                    }
                },
                "visibility": {
                    "com.linkedin.ugc.MemberNetworkVisibility": visibility
                }
            }

            post_resp = await client.post(
                f"{self.API_BASE}/ugcPosts",
                headers=headers,
                json=post_payload
            )
            if post_resp.status_code >= 400:
                logger.error(f"LinkedIn video ugcPost failed ({post_resp.status_code}): {post_resp.text}")
                raise self._parse_linkedin_error(post_resp)

            post_result = post_resp.json()
            post_id = post_result.get("id", "")
            logger.info(f"LinkedIn video post created successfully: {post_id}")
            return {
                "post_id": post_id,
                "post_url": f"https://www.linkedin.com/feed/update/{post_id}",
                "status": "published",
                "asset_urn": asset_urn
            }
    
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
