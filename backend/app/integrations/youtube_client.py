"""
YouTube integration for OAuth authentication and video upload
"""
import os
import logging
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
import httpx
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from googleapiclient.errors import HttpError

logger = logging.getLogger(__name__)


class YouTubeClient:
    """YouTube API client for authentication and video operations"""
    
    SCOPES = [
        'https://www.googleapis.com/auth/youtube.upload',
        'https://www.googleapis.com/auth/youtube.readonly',
        'https://www.googleapis.com/auth/youtube.force-ssl'
    ]
    
    def __init__(self):
        self.client_id = os.getenv("YOUTUBE_CLIENT_ID")
        self.client_secret = os.getenv("YOUTUBE_CLIENT_SECRET")
        self.redirect_uri = os.getenv(
            "YOUTUBE_REDIRECT_URI",
            "http://localhost:8000/api/v1/social-accounts/connect/callback"
        )
        
        if not self.client_id or not self.client_secret:
            logger.warning("YouTube credentials not configured in environment variables")
    
    def get_authorization_url(self, state: str = None) -> str:
        """
        Generate OAuth authorization URL
        
        Args:
            state: Optional state parameter for CSRF protection
            
        Returns:
            Authorization URL for user to visit
        """
        from urllib.parse import urlencode
        
        params = {
            'client_id': self.client_id,
            'redirect_uri': self.redirect_uri,
            'response_type': 'code',
            'scope': ' '.join(self.SCOPES),
            'access_type': 'offline',
            'prompt': 'consent',
            'state': state or 'default_state'
        }
        
        authorization_url = f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}"
        
        logger.info(
            "Generated YouTube authorization URL",
            extra={
                "redirect_uri": self.redirect_uri,
                "access_type": "offline",
                "prompt": "consent",
                "state": state
            }
        )
        return authorization_url
    
    def exchange_code_for_token(self, code: str) -> Dict[str, Any]:
        """
        Exchange authorization code for access token
        
        Args:
            code: Authorization code from OAuth callback
            
        Returns:
            Token information including access_token, refresh_token, expires_in
        """
        import requests
        
        token_url = "https://oauth2.googleapis.com/token"
        
        data = {
            'code': code,
            'client_id': self.client_id,
            'client_secret': self.client_secret,
            'redirect_uri': self.redirect_uri,
            'grant_type': 'authorization_code'
        }
        
        try:
            response = requests.post(token_url, data=data)
            response.raise_for_status()
            token_data = response.json()
            
            result = {
                "access_token": token_data['access_token'],
                "refresh_token": token_data.get('refresh_token'),
                "token_uri": token_url,
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "scopes": self.SCOPES,
                "expiry": None
            }
            
            if 'expires_in' in token_data:
                from datetime import datetime, timedelta
                result['expiry'] = (datetime.utcnow() + timedelta(seconds=token_data['expires_in'])).isoformat()
            
            logger.info("Successfully exchanged code for YouTube token")
            return result
            
        except Exception as e:
            logger.error(f"Failed to exchange code for token: {e}")
            raise
    
    def refresh_access_token(self, refresh_token: str) -> Dict[str, Any]:
        """
        Refresh expired access token
        
        Args:
            refresh_token: Refresh token
            
        Returns:
            New token information
        """
        try:
            credentials = Credentials(
                token=None,
                refresh_token=refresh_token,
                token_uri="https://oauth2.googleapis.com/token",
                client_id=self.client_id,
                client_secret=self.client_secret
            )
            
            # Refresh the token
            from google.auth.transport.requests import Request
            credentials.refresh(Request())
            
            token_data = {
                "access_token": credentials.token,
                "refresh_token": credentials.refresh_token,
                "expiry": credentials.expiry.isoformat() if credentials.expiry else None
            }
            
            logger.info("Successfully refreshed YouTube token")
            return token_data
            
        except Exception as e:
            logger.error(f"Failed to refresh token: {e}")
            raise
    
    def get_channel_info(self, access_token: str) -> Dict[str, Any]:
        """
        Get authenticated user's channel information
        
        Args:
            access_token: Valid access token
            
        Returns:
            Channel information
        """
        try:
            credentials = Credentials(token=access_token)
            youtube = build('youtube', 'v3', credentials=credentials)
            
            request = youtube.channels().list(
                part='snippet,statistics,contentDetails',
                mine=True
            )
            response = request.execute()
            
            if not response.get('items'):
                raise ValueError("No channel found for this account")
            
            channel = response['items'][0]
            
            return {
                "channel_id": channel['id'],
                "title": channel['snippet']['title'],
                "description": channel['snippet']['description'],
                "custom_url": channel['snippet'].get('customUrl', ''),
                "thumbnail": channel['snippet']['thumbnails']['default']['url'],
                "subscriber_count": int(channel['statistics'].get('subscriberCount', 0)),
                "video_count": int(channel['statistics'].get('videoCount', 0)),
                "view_count": int(channel['statistics'].get('viewCount', 0))
            }
            
        except HttpError as e:
            logger.error(f"YouTube API error: {e}")
            raise
        except Exception as e:
            logger.error(f"Failed to get channel info: {e}")
            raise

    def get_all_channels(self, access_token: str) -> List[Dict[str, Any]]:
        """
        Get all YouTube channels associated with the credentials (mine=True and managedByMe fallback)
        """
        try:
            credentials = Credentials(token=access_token)
            youtube = build('youtube', 'v3', credentials=credentials)
            
            channels_map = {}
            
            # Primary query: channels owned by user
            try:
                request = youtube.channels().list(
                    part='snippet,statistics,contentDetails',
                    mine=True
                )
                response = request.execute()
                for item in response.get('items', []):
                    ch_id = item['id']
                    channels_map[ch_id] = {
                        "channel_id": ch_id,
                        "title": item['snippet']['title'],
                        "description": item['snippet']['description'],
                        "custom_url": item['snippet'].get('customUrl', ''),
                        "thumbnail": item['snippet']['thumbnails']['default']['url'] if 'default' in item['snippet'].get('thumbnails', {}) else None,
                        "subscriber_count": int(item['statistics'].get('subscriberCount', 0)),
                        "video_count": int(item['statistics'].get('videoCount', 0)),
                        "view_count": int(item['statistics'].get('viewCount', 0))
                    }
            except Exception as exc:
                logger.warning(f"YouTube mine=True channel query warning: {exc}")
            
            # Secondary query: channels managed by user (if supported by scope/grant)
            try:
                managed_request = youtube.channels().list(
                    part='snippet,statistics,contentDetails',
                    managedByMe=True
                )
                managed_response = managed_request.execute()
                for item in managed_response.get('items', []):
                    ch_id = item['id']
                    if ch_id not in channels_map:
                        channels_map[ch_id] = {
                            "channel_id": ch_id,
                            "title": item['snippet']['title'],
                            "description": item['snippet']['description'],
                            "custom_url": item['snippet'].get('customUrl', ''),
                            "thumbnail": item['snippet']['thumbnails']['default']['url'] if 'default' in item['snippet'].get('thumbnails', {}) else None,
                            "subscriber_count": int(item['statistics'].get('subscriberCount', 0)),
                            "video_count": int(item['statistics'].get('videoCount', 0)),
                            "view_count": int(item['statistics'].get('viewCount', 0))
                        }
            except Exception as exc:
                logger.debug(f"YouTube managedByMe query skipped or not permitted: {exc}")
            
            channels = list(channels_map.values())
            logger.info(f"Retrieved {len(channels)} unique YouTube channels from API")
            return channels
            
        except HttpError as e:
            logger.error(f"YouTube API error: {e}")
            raise
        except Exception as e:
            logger.error(f"Failed to get YouTube channels: {e}")
            raise
    
    def upload_video(
        self,
        access_token: str,
        video_file_path: str,
        title: str,
        description: str = "",
        tags: List[str] = None,
        category_id: str = "22",  # Default to "People & Blogs"
        privacy_status: str = "public",  # public, private, unlisted
        made_for_kids: bool = False,
        thumbnail_path: Optional[str] = None,
        refresh_token: Optional[str] = None  # Add refresh_token parameter
    ) -> Dict[str, Any]:
        """
        Upload video to YouTube
        
        Args:
            access_token: Valid access token
            video_file_path: Path to video file
            title: Video title
            description: Video description
            tags: List of tags/hashtags
            category_id: YouTube category ID
            privacy_status: public, private, or unlisted
            made_for_kids: Whether video is made for kids
            thumbnail_path: Optional custom thumbnail path
            refresh_token: Optional refresh token for auto-refresh
            
        Returns:
            Upload response with video ID and URL
        """
        try:
            # Create credentials with refresh capability if refresh_token provided and client credentials are available
            if refresh_token and self.client_id and self.client_secret:
                logger.info("Using credentials with refresh token capability")
                credentials = Credentials(
                    token=access_token,
                    refresh_token=refresh_token,
                    token_uri="https://oauth2.googleapis.com/token",
                    client_id=self.client_id,
                    client_secret=self.client_secret,
                    scopes=self.SCOPES
                )
            else:
                logger.warning("Using credentials WITHOUT refresh token capability")
                credentials = Credentials(token=access_token)
            
            youtube = build('youtube', 'v3', credentials=credentials)
            
            # Prepare request body
            body = {
                'snippet': {
                    'title': title[:100],  # YouTube limit
                    'description': description[:5000],  # YouTube limit
                    'tags': tags[:500] if tags else [],  # YouTube limit
                    'categoryId': category_id
                },
                'status': {
                    'privacyStatus': privacy_status,
                    'selfDeclaredMadeForKids': made_for_kids
                }
            }
            
            # Create media upload
            media = MediaFileUpload(
                video_file_path,
                chunksize=-1,
                resumable=True
            )
            
            # Execute upload
            request = youtube.videos().insert(
                part=','.join(body.keys()),
                body=body,
                media_body=media
            )
            
            response = None
            while response is None:
                status, response = request.next_chunk()
                if status:
                    logger.info(f"Upload progress: {int(status.progress() * 100)}%")
            
            video_id = response['id']
            video_url = f"https://www.youtube.com/watch?v={video_id}"
            
            # Upload thumbnail if provided
            if thumbnail_path and os.path.exists(thumbnail_path):
                try:
                    youtube.thumbnails().set(
                        videoId=video_id,
                        media_body=MediaFileUpload(thumbnail_path)
                    ).execute()
                    logger.info(f"Thumbnail uploaded for video {video_id}")
                except Exception as e:
                    logger.warning(f"Failed to upload thumbnail: {e}")
            
            logger.info(f"Video uploaded successfully: {video_url}")
            
            return {
                "video_id": video_id,
                "video_url": video_url,
                "title": response['snippet']['title'],
                "status": response['status']['privacyStatus']
            }
            
        except HttpError as e:
            logger.error(f"YouTube API error during upload: {e}")
            raise
        except Exception as e:
            logger.error(f"Failed to upload video: {e}")
            raise
    
    def update_video(
        self,
        access_token: str,
        video_id: str,
        title: Optional[str] = None,
        description: Optional[str] = None,
        tags: Optional[List[str]] = None,
        privacy_status: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Update existing video metadata
        
        Args:
            access_token: Valid access token
            video_id: YouTube video ID
            title: New title (optional)
            description: New description (optional)
            tags: New tags (optional)
            privacy_status: New privacy status (optional)
            
        Returns:
            Updated video information
        """
        try:
            credentials = Credentials(token=access_token)
            youtube = build('youtube', 'v3', credentials=credentials)
            
            # First, get current video details
            video_response = youtube.videos().list(
                part='snippet,status',
                id=video_id
            ).execute()
            
            if not video_response.get('items'):
                raise ValueError(f"Video {video_id} not found")
            
            video = video_response['items'][0]
            
            # Update fields
            if title:
                video['snippet']['title'] = title[:100]
            if description:
                video['snippet']['description'] = description[:5000]
            if tags:
                video['snippet']['tags'] = tags[:500]
            if privacy_status:
                video['status']['privacyStatus'] = privacy_status
            
            # Update video
            update_response = youtube.videos().update(
                part='snippet,status',
                body=video
            ).execute()
            
            logger.info(f"Video {video_id} updated successfully")
            
            return {
                "video_id": update_response['id'],
                "title": update_response['snippet']['title'],
                "status": update_response['status']['privacyStatus']
            }
            
        except HttpError as e:
            logger.error(f"YouTube API error during update: {e}")
            raise
        except Exception as e:
            logger.error(f"Failed to update video: {e}")
            raise
    
    def delete_video(self, access_token: str, video_id: str) -> bool:
        """
        Delete a video from YouTube
        
        Args:
            access_token: Valid access token
            video_id: YouTube video ID
            
        Returns:
            True if deleted successfully
        """
        try:
            credentials = Credentials(token=access_token)
            youtube = build('youtube', 'v3', credentials=credentials)
            
            youtube.videos().delete(id=video_id).execute()
            logger.info(f"Video {video_id} deleted successfully")
            return True
            
        except HttpError as e:
            logger.error(f"YouTube API error during deletion: {e}")
            raise
        except Exception as e:
            logger.error(f"Failed to delete video: {e}")
            raise
    
    def get_video_analytics(self, access_token: str, video_id: str) -> Dict[str, Any]:
        """
        Get basic video statistics
        
        Args:
            access_token: Valid access token
            video_id: YouTube video ID
            
        Returns:
            Video statistics
        """
        try:
            credentials = Credentials(token=access_token)
            youtube = build('youtube', 'v3', credentials=credentials)
            
            request = youtube.videos().list(
                part='statistics,snippet',
                id=video_id
            )
            response = request.execute()
            
            if not response.get('items'):
                raise ValueError(f"Video {video_id} not found")
            
            video = response['items'][0]
            stats = video['statistics']
            
            return {
                "video_id": video_id,
                "views": int(stats.get('viewCount', 0)),
                "likes": int(stats.get('likeCount', 0)),
                "comments": int(stats.get('commentCount', 0)),
                "favorites": int(stats.get('favoriteCount', 0)),
                "published_at": video['snippet']['publishedAt']
            }
            
        except HttpError as e:
            logger.error(f"YouTube API error: {e}")
            raise
        except Exception as e:
            logger.error(f"Failed to get video analytics: {e}")
            raise
