"""
YouTube Analytics Service
Fetches comprehensive analytics data from YouTube API
"""
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

logger = logging.getLogger(__name__)


class YouTubeAnalyticsService:
    """Service to fetch YouTube channel analytics"""
    
    def __init__(self, access_token: str, refresh_token: Optional[str] = None):
        """
        Initialize YouTube Analytics Service
        
        Args:
            access_token: Valid YouTube access token
            refresh_token: Optional refresh token for auto-refresh
        """
        self.access_token = access_token
        self.refresh_token = refresh_token
        
        # Create credentials
        if refresh_token:
            import os
            self.credentials = Credentials(
                token=access_token,
                refresh_token=refresh_token,
                token_uri="https://oauth2.googleapis.com/token",
                client_id=os.getenv("YOUTUBE_CLIENT_ID"),
                client_secret=os.getenv("YOUTUBE_CLIENT_SECRET")
            )
        else:
            self.credentials = Credentials(token=access_token)
        
        self.youtube = build('youtube', 'v3', credentials=self.credentials)
    
    def get_channel_stats(self) -> Dict[str, Any]:
        """
        Get comprehensive channel statistics
        
        Returns:
            Dict with channel stats including subscribers, views, video count
        """
        try:
            request = self.youtube.channels().list(
                part='snippet,statistics,contentDetails,brandingSettings',
                mine=True
            )
            response = request.execute()
            
            if not response.get('items'):
                raise ValueError("No channel found for this account")
            
            channel = response['items'][0]
            snippet = channel['snippet']
            stats = channel['statistics']
            
            return {
                "channel_id": channel['id'],
                "title": snippet['title'],
                "description": snippet.get('description', ''),
                "custom_url": snippet.get('customUrl', ''),
                "published_at": snippet.get('publishedAt'),
                "thumbnail": snippet['thumbnails']['high']['url'] if 'high' in snippet['thumbnails'] else snippet['thumbnails']['default']['url'],
                "country": snippet.get('country', ''),
                "subscriber_count": int(stats.get('subscriberCount', 0)),
                "view_count": int(stats.get('viewCount', 0)),
                "video_count": int(stats.get('videoCount', 0)),
                "hidden_subscriber_count": stats.get('hiddenSubscriberCount', False),
                "uploads_playlist_id": channel['contentDetails']['relatedPlaylists']['uploads']
            }
            
        except HttpError as e:
            logger.error(f"YouTube API error getting channel stats: {e}")
            raise
        except Exception as e:
            logger.error(f"Failed to get channel stats: {e}")
            raise
    
    def get_all_videos(self, max_results: int = 50) -> List[Dict[str, Any]]:
        """
        Get all videos from the channel with statistics
        
        Args:
            max_results: Maximum number of videos to fetch (default 50)
            
        Returns:
            List of videos with stats
        """
        try:
            # First get channel to get uploads playlist ID
            channel_stats = self.get_channel_stats()
            uploads_playlist_id = channel_stats['uploads_playlist_id']
            
            # Get videos from uploads playlist
            videos = []
            next_page_token = None
            
            while len(videos) < max_results:
                request = self.youtube.playlistItems().list(
                    part='snippet,contentDetails',
                    playlistId=uploads_playlist_id,
                    maxResults=min(50, max_results - len(videos)),
                    pageToken=next_page_token
                )
                response = request.execute()
                
                # Extract video IDs
                video_ids = [item['contentDetails']['videoId'] for item in response.get('items', [])]
                
                if not video_ids:
                    break
                
                # Get detailed stats for these videos
                videos_request = self.youtube.videos().list(
                    part='snippet,statistics,contentDetails',
                    id=','.join(video_ids)
                )
                videos_response = videos_request.execute()
                
                for video in videos_response.get('items', []):
                    videos.append(self._format_video_data(video))
                
                next_page_token = response.get('nextPageToken')
                if not next_page_token:
                    break
            
            return videos
            
        except HttpError as e:
            logger.error(f"YouTube API error getting videos: {e}")
            raise
        except Exception as e:
            logger.error(f"Failed to get videos: {e}")
            raise
    
    def get_top_videos(self, limit: int = 10, days: int = 30) -> List[Dict[str, Any]]:
        """
        Get top performing videos by views
        
        Args:
            limit: Number of top videos to return
            days: Number of days to look back (for filtering recent videos)
            
        Returns:
            List of top videos sorted by view count
        """
        try:
            all_videos = self.get_all_videos(max_results=100)

            # Sort by view count (days filter reserved for future use)
            _ = days
            sorted_videos = sorted(
                all_videos,
                key=lambda x: x['statistics']['view_count'],
                reverse=True
            )
            
            return sorted_videos[:limit]
            
        except Exception as e:
            logger.error(f"Failed to get top videos: {e}")
            raise
    
    def get_video_comments(self, video_id: str, max_results: int = 100) -> List[Dict[str, Any]]:
        """
        Get comments for a specific video
        
        Args:
            video_id: YouTube video ID
            max_results: Maximum number of comments to fetch
            
        Returns:
            List of comments with details
        """
        try:
            comments = []
            next_page_token = None
            
            while len(comments) < max_results:
                request = self.youtube.commentThreads().list(
                    part='snippet',
                    videoId=video_id,
                    maxResults=min(100, max_results - len(comments)),
                    pageToken=next_page_token,
                    textFormat='plainText',
                    order='relevance'  # or 'time'
                )
                response = request.execute()
                
                for item in response.get('items', []):
                    top_comment = item['snippet']['topLevelComment']['snippet']
                    comments.append({
                        "comment_id": item['id'],
                        "author": top_comment['authorDisplayName'],
                        "author_channel_url": top_comment.get('authorChannelUrl', ''),
                        "text": top_comment['textDisplay'],
                        "like_count": top_comment.get('likeCount', 0),
                        "published_at": top_comment['publishedAt'],
                        "updated_at": top_comment['updatedAt'],
                        "reply_count": item['snippet'].get('totalReplyCount', 0)
                    })
                
                next_page_token = response.get('nextPageToken')
                if not next_page_token:
                    break
            
            return comments
            
        except HttpError as e:
            if e.resp.status == 403:
                logger.warning(f"Comments disabled for video {video_id}")
                return []
            logger.error(f"YouTube API error getting comments: {e}")
            raise
        except Exception as e:
            logger.error(f"Failed to get comments: {e}")
            raise
    
    def get_all_comments(self, video_limit: int = 10, comments_per_video: int = 20) -> List[Dict[str, Any]]:
        """
        Get recent comments across multiple videos
        
        Args:
            video_limit: Number of recent videos to check
            comments_per_video: Max comments per video
            
        Returns:
            List of recent comments across videos
        """
        try:
            videos = self.get_all_videos(max_results=video_limit)
            all_comments = []
            
            for video in videos:
                try:
                    video_comments = self.get_video_comments(
                        video['video_id'],
                        max_results=comments_per_video
                    )
                    # Add video info to each comment
                    for comment in video_comments:
                        comment['video_id'] = video['video_id']
                        comment['video_title'] = video['title']
                    all_comments.extend(video_comments)
                except Exception as e:
                    logger.warning(f"Failed to get comments for video {video['video_id']}: {e}")
                    continue
            
            # Sort by published date (most recent first)
            all_comments.sort(key=lambda x: x['published_at'], reverse=True)
            
            return all_comments
            
        except Exception as e:
            logger.error(f"Failed to get all comments: {e}")
            raise
    
    def calculate_engagement_metrics(self, videos: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Calculate engagement metrics across videos
        
        Args:
            videos: List of videos with statistics
            
        Returns:
            Dict with aggregated engagement metrics
        """
        if not videos:
            return {
                "total_views": 0,
                "total_likes": 0,
                "total_comments": 0,
                "average_views": 0,
                "average_likes": 0,
                "average_comments": 0,
                "engagement_rate": 0,
                "like_rate": 0,
                "comment_rate": 0
            }
        
        total_views = sum(v['statistics']['view_count'] for v in videos)
        total_likes = sum(v['statistics']['like_count'] for v in videos)
        total_comments = sum(v['statistics']['comment_count'] for v in videos)
        
        video_count = len(videos)
        
        avg_views = total_views / video_count if video_count > 0 else 0
        avg_likes = total_likes / video_count if video_count > 0 else 0
        avg_comments = total_comments / video_count if video_count > 0 else 0
        
        # Engagement rate = (likes + comments) / views * 100
        engagement_rate = ((total_likes + total_comments) / total_views * 100) if total_views > 0 else 0
        like_rate = (total_likes / total_views * 100) if total_views > 0 else 0
        comment_rate = (total_comments / total_views * 100) if total_views > 0 else 0
        
        return {
            "total_views": total_views,
            "total_likes": total_likes,
            "total_comments": total_comments,
            "average_views": round(avg_views, 2),
            "average_likes": round(avg_likes, 2),
            "average_comments": round(avg_comments, 2),
            "engagement_rate": round(engagement_rate, 2),
            "like_rate": round(like_rate, 2),
            "comment_rate": round(comment_rate, 2)
        }
    
    def get_comprehensive_analytics(self) -> Dict[str, Any]:
        """
        Get comprehensive analytics including channel, videos, and engagement
        
        Returns:
            Dict with complete analytics data
        """
        try:
            logger.info("Fetching comprehensive YouTube analytics...")
            
            # Get channel stats
            channel_stats = self.get_channel_stats()
            
            # Get all videos
            videos = self.get_all_videos(max_results=50)
            
            # Get top videos
            top_videos = self.get_top_videos(limit=10, days=30)
            
            # Get recent comments
            recent_comments = self.get_all_comments(video_limit=5, comments_per_video=10)
            
            # Calculate engagement
            engagement_metrics = self.calculate_engagement_metrics(videos)
            
            logger.info("Successfully fetched YouTube analytics")
            
            return {
                "channel": channel_stats,
                "videos": videos,
                "top_videos": top_videos,
                "recent_comments": recent_comments[:20],  # Limit to 20 most recent
                "engagement_metrics": engagement_metrics,
                "last_updated": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Failed to get comprehensive analytics: {e}")
            raise
    
    def _format_video_data(self, video: Dict[str, Any]) -> Dict[str, Any]:
        """
        Format raw video data from YouTube API
        
        Args:
            video: Raw video data from API
            
        Returns:
            Formatted video dict
        """
        snippet = video['snippet']
        stats = video.get('statistics', {})
        content_details = video.get('contentDetails', {})
        
        return {
            "video_id": video['id'],
            "title": snippet['title'],
            "description": snippet.get('description', ''),
            "published_at": snippet['publishedAt'],
            "thumbnail": snippet['thumbnails']['high']['url'] if 'high' in snippet['thumbnails'] else snippet['thumbnails']['default']['url'],
            "duration": content_details.get('duration', ''),
            "tags": snippet.get('tags', []),
            "category_id": snippet.get('categoryId', ''),
            "statistics": {
                "view_count": int(stats.get('viewCount', 0)),
                "like_count": int(stats.get('likeCount', 0)),
                "comment_count": int(stats.get('commentCount', 0)),
                "favorite_count": int(stats.get('favoriteCount', 0))
            }
        }
