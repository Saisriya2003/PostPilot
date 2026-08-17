"""
Publishing service for posting content to social media platforms
"""
import os
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.models.base import (
    Post, PostPlatform, SocialAccount, Platform, Media,
    PostStatusEnum
)
from app.integrations.youtube_client import YouTubeClient
from app.integrations.linkedin_client import LinkedInClient
from app.integrations.twitter_client import TwitterClient
from app.integrations.meta_client import MetaClient
from app.integrations.tiktok_client import TikTokClient

logger = logging.getLogger(__name__)


class PublishingService:
    """Service for publishing content to social media platforms"""
    
    def __init__(self, db: Session):
        self.db = db
        self.youtube_client = YouTubeClient()
        self.linkedin_client = LinkedInClient()
        self.twitter_client = TwitterClient()
        self.instagram_client = MetaClient(platform="instagram")
        self.facebook_client = MetaClient(platform="facebook")
        self.meta_client = self.facebook_client  # backward-compatible alias
        self.tiktok_client = TikTokClient()

    def _meta_client_for(self, platform_type: str) -> MetaClient:
        if (platform_type or "").lower() == "instagram":
            return self.instagram_client
        return self.facebook_client

    async def refresh_token_if_needed(self, account: SocialAccount) -> str:
        """
        Refresh access token if expired
        
        Args:
            account: Social account
            
        Returns:
            Valid access token
        """
        # Check if token is still valid by expiry timestamp
        if account.token_expires_at and account.token_expires_at > datetime.utcnow():
            logger.info(f"Token still valid for account {account.id}, expires at {account.token_expires_at}")
            return account.access_token

        # No expiry stored (common for Meta long-lived page tokens) — try existing token first
        if not account.token_expires_at and account.access_token:
            logger.info(
                f"No token_expires_at for account {account.id} ({account.username}); "
                f"using existing access token"
            )
            return account.access_token

        # Token expired and we need a refresh
        if not account.refresh_token:
            logger.error(f"Token expired/invalid and no refresh token available for account {account.id} ({account.username})")
            raise ValueError(f"Token expired and no refresh token available for {account.username}. Please reconnect your account.")
        
        try:
            platform_type = account.platform.platform_type.value
            logger.info(f"Refreshing token for {platform_type} account {account.id}")
            
            if platform_type == "youtube":
                token_data = self.youtube_client.refresh_access_token(account.refresh_token)
            elif platform_type == "twitter":
                token_data = await self.twitter_client.refresh_access_token(account.refresh_token)
            elif platform_type == "tiktok":
                token_data = await self.tiktok_client.refresh_access_token(account.refresh_token)
            else:
                # LinkedIn and Meta tokens are long-lived, shouldn't need refresh often
                logger.warning(f"No token refresh method for {platform_type}, using existing token")
                return account.access_token
            
            # Update account with new token
            account.access_token = token_data["access_token"]
            if token_data.get("refresh_token"):
                account.refresh_token = token_data["refresh_token"]
            if token_data.get("expires_in"):
                account.token_expires_at = datetime.utcnow() + timedelta(seconds=token_data["expires_in"])
            elif token_data.get("expiry"):
                from dateutil import parser
                account.token_expires_at = parser.parse(token_data["expiry"])
            
            self.db.commit()
            logger.info(f"Token refreshed successfully for {platform_type} account {account.id}")
            
            return account.access_token
            
        except Exception as e:
            logger.error(f"Failed to refresh token for account {account.id}: {e}", exc_info=True)
            account.is_connected = False
            self.db.commit()
            raise ValueError(f"Failed to refresh token: {str(e)}. Please reconnect your account.")
    
    def _resolve_public_media_url(self, media_file: Optional[Media]) -> Optional[str]:
        """Return a public HTTPS URL Meta can fetch (never a local Windows path)."""
        if not media_file:
            return None

        url = (media_file.file_url or "").strip()
        if url.startswith("http://") or url.startswith("https://"):
            return url

        path = (media_file.file_path or "").replace("\\", "/")
        if not path:
            return None

        if "/uploads/" in path:
            relative = "uploads/" + path.split("/uploads/", 1)[1]
        elif path.startswith("uploads/"):
            relative = path
        else:
            relative = f"uploads/videos/{os.path.basename(path)}"

        base = (os.getenv("PUBLIC_BASE_URL") or "").rstrip("/")
        if not base:
            redirect = os.getenv("META_REDIRECT_URI", "")
            if redirect.startswith("http"):
                from urllib.parse import urlparse
                parsed = urlparse(redirect)
                base = f"{parsed.scheme}://{parsed.netloc}"
        if not base:
            base = "http://localhost:8000"

        return f"{base}/{relative}"

    def format_caption_with_hashtags(self, caption: str, hashtags: List[str], platform: str) -> str:
        """
        Format caption with hashtags for specific platform
        
        Args:
            caption: Base caption text
            hashtags: List of hashtags
            platform: Platform type
            
        Returns:
            Formatted caption
        """
        # Clean hashtags (remove # if present)
        clean_hashtags = [tag.strip('#').strip() for tag in hashtags if tag.strip()]
        
        # Format hashtags based on platform
        if platform in ["instagram", "tiktok"]:
            # Instagram and TikTok: hashtags in caption
            hashtag_str = " ".join([f"#{tag}" for tag in clean_hashtags])
            return f"{caption}\n\n{hashtag_str}"
        
        elif platform == "twitter":
            # Twitter: hashtags in tweet, mind character limit
            hashtag_str = " ".join([f"#{tag}" for tag in clean_hashtags])
            full_text = f"{caption} {hashtag_str}"
            if len(full_text) > 280:
                # Truncate caption to fit
                available_length = 280 - len(hashtag_str) - 1
                caption = caption[:available_length].rstrip() + "..."
                full_text = f"{caption} {hashtag_str}"
            return full_text
        
        elif platform == "linkedin":
            # LinkedIn: hashtags at end
            hashtag_str = " ".join([f"#{tag}" for tag in clean_hashtags])
            return f"{caption}\n\n{hashtag_str}"
        
        elif platform == "youtube":
            # YouTube: hashtags in description
            hashtag_str = " ".join([f"#{tag}" for tag in clean_hashtags])
            return f"{caption}\n\n{hashtag_str}"
        
        else:
            # Default: append hashtags
            hashtag_str = " ".join([f"#{tag}" for tag in clean_hashtags])
            return f"{caption}\n\n{hashtag_str}"
    
    def _get_customizations(self, post: Post, platform_type: str) -> Dict[str, Any]:
        metadata = post.post_metadata or {}
        custom = (metadata.get("platform_customizations") or {}).get(platform_type) or {}
        return custom if isinstance(custom, dict) else {}

    def _normalize_post_type(self, value: str) -> str:
        text = (value or "post").strip().lower()
        if "short" in text:
            return "short"
        if "reel" in text:
            return "reel"
        return "post"

    def _privacy_from_custom(self, custom: Dict[str, Any]) -> str:
        visibility = str(custom.get("visibility") or "Public").strip().lower()
        if visibility in {"private", "followers only", "unlisted"}:
            return "private"
        return "public"

    def _get_platform_content(self, post: Post, platform_type: str) -> tuple[str, List[str]]:
        metadata = post.post_metadata or {}
        platform_captions = metadata.get("platform_captions", {}) or {}
        platform_hashtags = metadata.get("platform_hashtags", {}) or {}

        caption = platform_captions.get(platform_type) or post.caption or ""
        hashtags = platform_hashtags.get(platform_type) or metadata.get("hashtags", []) or []
        return caption, [str(tag).strip() for tag in hashtags if str(tag).strip()]


    async def publish_to_youtube(
        self,
        account: SocialAccount,
        post: Post,
        media_file: Media
    ) -> Dict[str, Any]:
        """
        Publish video to YouTube
        
        Args:
            account: YouTube account
            post: Post object
            media_file: Video media file
            
        Returns:
            Publication result
        """
        try:
            logger.info(f"Publishing to YouTube for account {account.id}")
            logger.info(f"Account has refresh_token: {bool(account.refresh_token)}")
            if not media_file or not getattr(media_file, "file_path", None):
                raise ValueError("YouTube publish requires a video file")
            logger.info(f"Video file path: {media_file.file_path}")
            
            access_token = await self.refresh_token_if_needed(account)
            
            caption, hashtags = self._get_platform_content(post, "youtube")
            custom = self._get_customizations(post, "youtube")
            post_type = self._normalize_post_type(str(custom.get("postType") or "Post"))
            privacy_status = self._privacy_from_custom(custom)
            made_for_kids = bool(custom.get("madeForKids", False))

            # Format description with hashtags
            description = self.format_caption_with_hashtags(
                caption,
                hashtags,
                "youtube"
            )
            # YouTube Shorts: include #Shorts so YouTube classifies it
            if post_type == "short" and "#shorts" not in description.lower():
                description = f"{description}\n\n#Shorts".strip()

            # Clean tags for YouTube API (remove leading '#')
            clean_tags = [t.strip().lstrip('#').strip() for t in (hashtags or []) if t and t.strip()]
            if post_type == "short" and "Shorts" not in clean_tags:
                clean_tags = ["Shorts", *clean_tags]

            title = post.title or (post.caption or "Video Upload")[:100]
            if post_type == "short" and "#shorts" not in title.lower() and len(title) < 90:
                title = f"{title} #Shorts"

            logger.info(
                f"Uploading video: title='{title[:50]}', file={media_file.file_path}, "
                f"privacy={privacy_status}, type={post_type}, kids={made_for_kids}"
            )
            
            # Upload video with refresh_token for auto-refresh capability
            result = self.youtube_client.upload_video(
                access_token=access_token,
                video_file_path=media_file.file_path,
                title=title,
                description=description,
                tags=clean_tags,
                privacy_status=privacy_status,
                made_for_kids=made_for_kids,
                refresh_token=account.refresh_token  # Pass refresh_token
            )
            
            logger.info(f"Video uploaded successfully: {result.get('video_url')}")
            
            return {
                "success": True,
                "external_post_id": result["video_id"],
                "external_url": result["video_url"],
                "platform": "youtube",
                "post_type": post_type,
            }
            
        except Exception as e:
            logger.error(f"Failed to publish to YouTube: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e),
                "platform": "youtube"
            }
    
    async def publish_to_linkedin(
        self,
        account: SocialAccount,
        post: Post,
        media_file: Optional[Media] = None
    ) -> Dict[str, Any]:
        """
        Publish post to LinkedIn
        
        Args:
            account: LinkedIn account
            post: Post object
            media_file: Optional media file
            
        Returns:
            Publication result
        """
        try:
            access_token = await self.refresh_token_if_needed(account)
            
            caption, hashtags = self._get_platform_content(post, "linkedin")
            
            # Format text with hashtags
            text = self.format_caption_with_hashtags(
                caption,
                hashtags,
                "linkedin"
            )
            
            # Get user ID from account metadata
            user_id = account.account_id
            
            # Publish based on media type
            if media_file and media_file.media_type.value == "video" and media_file.file_path and os.path.exists(media_file.file_path):
                result = await self.linkedin_client.create_video_post(
                    access_token=access_token,
                    user_id=user_id,
                    text=text,
                    video_path=media_file.file_path,
                    title=post.title,
                )
            elif media_file and media_file.media_type.value == "image":
                result = await self.linkedin_client.create_image_post(
                    access_token=access_token,
                    user_id=user_id,
                    text=text,
                    image_url=media_file.file_url or media_file.file_path
                )
            else:
                result = await self.linkedin_client.create_text_post(
                    access_token=access_token,
                    user_id=user_id,
                    text=text
                )
            
            return {
                "success": True,
                "external_post_id": result["post_id"],
                "external_url": result["post_url"],
                "platform": "linkedin"
            }
            
        except Exception as e:
            logger.error(f"Failed to publish to LinkedIn: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e),
                "platform": "linkedin"
            }
    
    async def publish_to_twitter(
        self,
        account: SocialAccount,
        post: Post,
        media_file: Optional[Media] = None
    ) -> Dict[str, Any]:
        """
        Publish tweet to Twitter/X
        
        Args:
            account: Twitter account
            post: Post object
            media_file: Optional media file
            
        Returns:
            Publication result
        """
        try:
            access_token = await self.refresh_token_if_needed(account)
            
            caption, hashtags = self._get_platform_content(post, "twitter")
            
            # Format tweet with hashtags
            tweet_text = self.format_caption_with_hashtags(
                caption,
                hashtags,
                "twitter"
            )
            
            # Upload media if present
            media_ids = []
            if media_file and media_file.media_type.value in ["image", "video"]:
                with open(media_file.file_path, "rb") as f:
                    media_data = f.read()
                
                media_id = await self.twitter_client.upload_media(
                    access_token=access_token,
                    media_data=media_data,
                    media_type=media_file.mime_type
                )
                media_ids.append(media_id)
            
            # Create tweet
            result = await self.twitter_client.create_tweet(
                access_token=access_token,
                text=tweet_text,
                media_ids=media_ids if media_ids else None
            )
            
            return {
                "success": True,
                "external_post_id": result["tweet_id"],
                "external_url": result["tweet_url"],
                "platform": "twitter"
            }
            
        except Exception as e:
            logger.error(f"Failed to publish to Twitter: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e),
                "platform": "twitter"
            }
    
    async def publish_to_instagram(
        self,
        account: SocialAccount,
        post: Post,
        media_file: Media
    ) -> Dict[str, Any]:
        """
        Publish post to Instagram
        
        Args:
            account: Instagram account
            post: Post object
            media_file: Media file (image or video)
            
        Returns:
            Publication result
        """
        try:
            access_token = await self.refresh_token_if_needed(account)
            ig_account_id = account.account_id
            
            caption, hashtags = self._get_platform_content(post, "instagram")
            custom = self._get_customizations(post, "instagram")
            post_type = self._normalize_post_type(str(custom.get("postType") or "Post"))
            
            # Format caption with hashtags
            caption = self.format_caption_with_hashtags(
                caption,
                hashtags,
                "instagram"
            )
            
            # Instagram requires a publicly reachable HTTPS URL (via ngrok in local dev)
            public_url = self._resolve_public_media_url(media_file)
            if not public_url or not public_url.startswith("http"):
                raise ValueError(
                    "Instagram needs a public media URL. Set PUBLIC_BASE_URL to your ngrok HTTPS URL "
                    "and keep ngrok running (`ngrok http 8000`)."
                )
            if "localhost" in public_url or "127.0.0.1" in public_url:
                raise ValueError(
                    f"Instagram cannot fetch localhost URLs ({public_url}). "
                    "Start ngrok and set PUBLIC_BASE_URL in backend/.env."
                )

            # Video on IG is published as REELS. Post => also share to feed; Reel => reels tab (+ feed share).
            share_to_feed = True
            media_kind = "REELS" if media_file.media_type.value == "video" else "IMAGE"
            if media_file.media_type.value == "video" and post_type == "post":
                # Feed-oriented publish still uses REELS container with share_to_feed
                share_to_feed = True
            elif media_file.media_type.value == "video" and post_type == "reel":
                share_to_feed = True

            logger.info(
                f"Publishing to Instagram as {post_type} ({media_kind}), share_to_feed={share_to_feed}, url={public_url}"
            )

            if media_file.media_type.value == "video":
                result = await self.instagram_client.post_to_instagram(
                    ig_account_id=ig_account_id,
                    access_token=access_token,
                    video_url=public_url,
                    caption=caption,
                    media_type=media_kind,
                    share_to_feed=share_to_feed,
                )
            else:  # image
                result = await self.instagram_client.post_to_instagram(
                    ig_account_id=ig_account_id,
                    access_token=access_token,
                    image_url=public_url,
                    caption=caption,
                    media_type="IMAGE",
                )
            
            return {
                "success": True,
                "external_post_id": result["media_id"],
                "external_url": result["instagram_url"],
                "platform": "instagram",
                "post_type": post_type,
            }
            
        except Exception as e:
            logger.error(f"Failed to publish to Instagram: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e),
                "platform": "instagram"
            }
    
    async def publish_to_facebook(
        self,
        account: SocialAccount,
        post: Post,
        media_file: Optional[Media] = None
    ) -> Dict[str, Any]:
        """
        Publish post to Facebook
        
        Args:
            account: Facebook account
            post: Post object
            media_file: Optional media file
            
        Returns:
            Publication result
        """
        try:
            access_token = await self.refresh_token_if_needed(account)
            page_id = account.account_id
            
            caption, hashtags = self._get_platform_content(post, "facebook")
            custom = self._get_customizations(post, "facebook")
            post_type = self._normalize_post_type(str(custom.get("postType") or "Post"))
            
            # Format message with hashtags
            message = self.format_caption_with_hashtags(
                caption,
                hashtags,
                "facebook"
            )
            
            # Publish video (multipart local file) or image/text
            if media_file and media_file.media_type.value == "video" and media_file.file_path and os.path.exists(media_file.file_path):
                if post_type == "reel":
                    logger.info("Publishing Facebook Reel via video_reels API")
                    result = await self.facebook_client.post_facebook_reel(
                        page_id=page_id,
                        access_token=access_token,
                        video_path=media_file.file_path,
                        description=message,
                    )
                else:
                    logger.info("Publishing Facebook feed video via /videos API")
                    result = await self.facebook_client.post_facebook_video(
                        page_id=page_id,
                        access_token=access_token,
                        video_path=media_file.file_path,
                        description=message,
                    )
            else:
                image_url = None
                if media_file and media_file.media_type.value == "image":
                    image_url = self._resolve_public_media_url(media_file)

                result = await self.facebook_client.post_to_facebook(
                    page_id=page_id,
                    access_token=access_token,
                    message=message,
                    image_url=image_url
                )
            
            return {
                "success": True,
                "external_post_id": result["post_id"],
                "external_url": result["facebook_url"],
                "platform": "facebook",
                "post_type": post_type,
            }
            
        except Exception as e:
            logger.error(f"Failed to publish to Facebook: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e),
                "platform": "facebook"
            }
    
    async def publish_to_tiktok(
        self,
        account: SocialAccount,
        post: Post,
        media_file: Media
    ) -> Dict[str, Any]:
        """
        Publish video to TikTok
        
        Args:
            account: TikTok account
            post: Post object
            media_file: Video media file
            
        Returns:
            Publication result
        """
        try:
            access_token = await self.refresh_token_if_needed(account)
            open_id = account.account_id
            
            caption, hashtags = self._get_platform_content(post, "tiktok")
            
            # Format title with hashtags
            title = self.format_caption_with_hashtags(
                caption,
                hashtags,
                "tiktok"
            )
            
            # Read video file
            with open(media_file.file_path, "rb") as f:
                video_data = f.read()
            
            # Upload and publish
            result = await self.tiktok_client.upload_and_publish_video(
                access_token=access_token,
                open_id=open_id,
                video_data=video_data,
                title=title
            )
            
            return {
                "success": True,
                "external_post_id": result["publish_id"],
                "external_url": f"https://www.tiktok.com/@{account.username}",
                "platform": "tiktok"
            }
            
        except Exception as e:
            logger.error(f"Failed to publish to TikTok: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e),
                "platform": "tiktok"
            }
    
    async def publish_to_platform(
        self,
        post: Post,
        platform: Platform,
        account: SocialAccount,
        media_file: Optional[Media] = None
    ) -> PostPlatform:
        """
        Publish post to a single platform
        
        Args:
            post: Post object
            platform: Platform object
            account: Social account
            media_file: Optional media file
            
        Returns:
            PostPlatform record
        """
        platform_type = platform.platform_type.value
        
        # Check if PostPlatform record exists
        post_platform = self.db.query(PostPlatform).filter(
            PostPlatform.post_id == post.id,
            PostPlatform.platform_id == platform.id,
            PostPlatform.social_account_id == account.id
        ).first()
        
        if not post_platform:
            post_platform = PostPlatform(
                post_id=post.id,
                platform_id=platform.id,
                social_account_id=account.id,
                status=PostStatusEnum.SCHEDULED
            )
            self.db.add(post_platform)
            self.db.commit()
            self.db.refresh(post_platform)
        
        try:
            # Publish to appropriate platform
            if platform_type == "youtube":
                result = await self.publish_to_youtube(account, post, media_file)
            elif platform_type == "linkedin":
                result = await self.publish_to_linkedin(account, post, media_file)
            elif platform_type == "twitter":
                result = await self.publish_to_twitter(account, post, media_file)
            elif platform_type == "instagram":
                result = await self.publish_to_instagram(account, post, media_file)
            elif platform_type == "facebook":
                result = await self.publish_to_facebook(account, post, media_file)
            elif platform_type == "tiktok":
                result = await self.publish_to_tiktok(account, post, media_file)
            else:
                raise ValueError(f"Unsupported platform: {platform_type}")
            
            # Update PostPlatform record
            if result["success"]:
                post_platform.status = PostStatusEnum.PUBLISHED
                post_platform.external_post_id = result.get("external_post_id")
                post_platform.external_url = result.get("external_url")
                post_platform.published_at = datetime.utcnow()
                post_platform.error_message = None
                logger.info(f"Successfully published post {post.id} to {platform_type}")
            else:
                post_platform.status = PostStatusEnum.FAILED
                err = result.get("error") or "Unknown publish error"
                post_platform.error_message = err
                post_platform.retry_count += 1
                logger.error(f"Failed to publish post {post.id} to {platform_type}: {err}")
            
            self.db.commit()
            self.db.refresh(post_platform)
            
            return post_platform
            
        except Exception as e:
            logger.error(f"Error publishing to {platform_type}: {e}", exc_info=True)
            post_platform.status = PostStatusEnum.FAILED
            post_platform.error_message = str(e)
            post_platform.retry_count += 1
            self.db.commit()
            self.db.refresh(post_platform)
            return post_platform
    
    async def publish_post(
        self,
        post_id: int,
        platform_ids: Optional[List[int]] = None,
        social_account_ids: Optional[List[int]] = None
    ) -> Dict[str, Any]:
        """
        Publish a post to selected platforms or specific social accounts
        
        Args:
            post_id: Post ID
            platform_ids: Optional list of platform IDs to publish to
            social_account_ids: Optional list of social account IDs to publish to
            
        Returns:
            Publication results
        """
        logger.info(f"=== PUBLISH POST START ===")
        logger.info(f"Post ID: {post_id}")
        logger.info(f"Platform IDs requested: {platform_ids}")
        logger.info(f"Social Account IDs requested: {social_account_ids}")
        
        # Get post
        post = self.db.query(Post).filter(Post.id == post_id).first()
        if not post:
            logger.error(f"Post {post_id} not found")
            raise ValueError(f"Post {post_id} not found")
        
        logger.info(f"Post found: user_id={post.user_id}, title='{post.title}'")
        
        # Get media files for the post
        media_files = self.db.query(Media).filter(Media.post_id == post_id).all()
        primary_media = media_files[0] if media_files else None
        logger.info(f"Media files found: {len(media_files)}")
        if primary_media:
            logger.info(f"Primary media: {primary_media.file_path}")
        
        # Get user's connected accounts
        accounts_query = self.db.query(SocialAccount).filter(
            SocialAccount.user_id == post.user_id,
            SocialAccount.is_active == True
        )
        
        # Filter by social accounts if specified, otherwise by platform if specified
        if social_account_ids:
            accounts_query = accounts_query.filter(
                SocialAccount.id.in_(social_account_ids)
            )
        elif platform_ids:
            accounts_query = accounts_query.filter(
                SocialAccount.platform_id.in_(platform_ids)
            )
        
        accounts = accounts_query.all()
        logger.info(f"Total accounts found (is_active=True): {len(accounts)}")
        
        for acc in accounts:
            logger.info(f"  - Account {acc.id}: platform_id={acc.platform_id}, username={acc.username}, is_connected={acc.is_connected}, has_access_token={bool(acc.access_token)}")
        
        if not accounts:
            logger.error(f"No accounts found for user {post.user_id} with platform_ids {platform_ids}")
            raise ValueError("No connected accounts found. Please connect your social media accounts first.")
        
        # Filter for connected accounts, but if none are connected, try to use disconnected ones with valid tokens
        connected_accounts = [acc for acc in accounts if acc.is_connected]
        logger.info(f"Connected accounts: {len(connected_accounts)}")
        
        if not connected_accounts:
            logger.warning(f"No connected accounts found, attempting to use accounts with tokens")
            # Try to find accounts with access tokens (might have been disconnected but still have valid tokens)
            accounts_with_tokens = [acc for acc in accounts if acc.access_token]
            logger.info(f"Accounts with access tokens: {len(accounts_with_tokens)}")
            
            if not accounts_with_tokens:
                raise ValueError("No connected accounts found. Please reconnect your social media accounts.")
            
            # Auto-reconnect accounts that have tokens
            for account in accounts_with_tokens:
                logger.info(f"Auto-reconnecting account {account.id} ({account.username})")
                account.is_connected = True
                self.db.commit()
            
            accounts = accounts_with_tokens
        else:
            accounts = connected_accounts
        
        # Publish to each platform
        results = []
        for account in accounts:
            platform = account.platform
            result = await self.publish_to_platform(
                post=post,
                platform=platform,
                account=account,
                media_file=primary_media
            )
            
            results.append({
                "platform": platform.platform_type.value,
                "platform_id": platform.id,
                "account_id": account.id,
                "status": result.status.value,
                "external_url": result.external_url,
                "error_message": result.error_message
            })
        
        # Update overall post status
        all_published = all(r["status"] == "published" for r in results)
        any_published = any(r["status"] == "published" for r in results)
        
        if all_published:
            post.status = PostStatusEnum.PUBLISHED
            post.published_at = datetime.utcnow()
        elif any_published:
            post.status = PostStatusEnum.PUBLISHED
            post.published_at = datetime.utcnow()
        else:
            post.status = PostStatusEnum.FAILED
        
        self.db.commit()
        
        return {
            "post_id": post_id,
            "overall_status": post.status.value,
            "published_at": post.published_at.isoformat() if post.published_at else None,
            "platforms": results
        }
