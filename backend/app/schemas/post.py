"""
Post-related Pydantic schemas for API validation
"""
from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum


class PostStatusEnum(str, Enum):
    DRAFT = "draft"
    SCHEDULED = "scheduled"
    PUBLISHED = "published"
    FAILED = "failed"
    ARCHIVED = "archived"


class PlatformTypeEnum(str, Enum):
    INSTAGRAM = "instagram"
    FACEBOOK = "facebook"
    TWITTER = "twitter"
    LINKEDIN = "linkedin"
    YOUTUBE = "youtube"
    TIKTOK = "tiktok"


# ========================
# POST SCHEMAS
# ========================

class PostBase(BaseModel):
    """Base post schema"""
    title: Optional[str] = None
    caption: str
    content: Optional[str] = None
    scheduled_for: Optional[datetime] = None


class PostCreate(PostBase):
    """Schema for creating a post"""
    organization_id: Optional[int] = None
    social_account_ids: List[int] = Field(
        default_factory=list,
        description="IDs of exact connected SocialAccount destinations to publish to"
    )
    platform_ids: List[int] = Field(
        default_factory=list,
        description="Deprecated: Platform IDs for legacy compatibility. Use social_account_ids instead."
    )
    account_ids: List[int] = Field(
        default_factory=list,
        description="Alias for social_account_ids"
    )
    media_ids: List[int] = Field(default_factory=list, description="Media files to attach")
    tag_names: List[str] = Field(default_factory=list, description="Tags/hashtags")


class PostUpdate(BaseModel):
    """Schema for updating a post"""
    title: Optional[str] = None
    caption: Optional[str] = None
    content: Optional[str] = None
    status: Optional[PostStatusEnum] = None
    scheduled_for: Optional[datetime] = None


class PostPlatformOut(BaseModel):
    """Post platform output schema"""
    id: int
    platform_id: int
    platform_name: str
    social_account_id: int
    account_username: str
    status: str
    external_post_id: Optional[str] = None
    external_url: Optional[str] = None
    views: int = 0
    likes: int = 0
    comments: int = 0
    shares: int = 0
    published_at: Optional[datetime] = None
    error_message: Optional[str] = None
    
    class Config:
        from_attributes = True


class PostOut(PostBase):
    """Post output schema"""
    id: int
    user_id: int
    organization_id: Optional[int] = None
    status: PostStatusEnum
    published_at: Optional[datetime] = None
    total_views: int = 0
    total_likes: int = 0
    total_comments: int = 0
    total_shares: int = 0
    engagement_rate: float = 0.0
    created_at: datetime
    updated_at: datetime
    
    # Relationships
    platforms: List[PostPlatformOut] = Field(default_factory=list)
    tags: List[str] = Field(default_factory=list)
    
    class Config:
        from_attributes = True


class PostListOut(BaseModel):
    """Post list output with pagination"""
    posts: List[PostOut]
    total: int
    page: int
    page_size: int
    total_pages: int


# ========================
# CAPTION/VIDEO ANALYSIS SCHEMAS
# ========================

class CaptionSuggestionRequest(BaseModel):
    """Request for caption suggestions"""
    media_type: str = "video"
    tone: str = "Professional"
    mode: str = "generate"  # generate or rewrite
    existing_caption: Optional[str] = None


class CaptionSuggestionResponse(BaseModel):
    """Response with caption suggestions"""
    caption: str
    hashtags: List[str] = Field(default_factory=list)
    cta: str = ""
    emoji_suggestions: Optional[List[str]] = Field(default_factory=list)


class VideoAnalysisRequest(BaseModel):
    """Request for video analysis"""
    tone: str = "Professional"
    mode: str = "generate"
    existing_caption: Optional[str] = None
    language: str = "en"
    enable_diarization: bool = True


class TranscriptionOut(BaseModel):
    """Transcription output"""
    full_text: str
    language: str
    duration: float
    speaker_segments: List[Dict[str, Any]] = Field(default_factory=list)
    formatted_transcript: str = ""
    summary: Dict[str, Any] = Field(default_factory=dict)


class VideoAnalysisResponse(BaseModel):
    """Complete video analysis response"""
    caption: str
    hashtags: List[str] = Field(default_factory=list)
    title: str = ""
    cta: str = ""
    emoji_suggestions: List[str] = Field(alias="emojiSuggestions", default_factory=list)
    analysis: Dict[str, Any] = Field(default_factory=dict)
    transcription: Optional[TranscriptionOut] = None
    
    class Config:
        populate_by_name = True


# ========================
# SCHEDULE SCHEMAS
# ========================

class ScheduleCreate(BaseModel):
    """Create a schedule for a post"""
    post_id: int
    scheduled_at: datetime
    timezone: str = "UTC"
    social_account_id: Optional[int] = None


class ScheduleOut(BaseModel):
    """Schedule output"""
    id: int
    post_id: int
    social_account_id: Optional[int] = None
    scheduled_at: datetime
    timezone: str
    is_sent: bool
    sent_at: Optional[datetime] = None
    error_message: Optional[str] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


# ========================
# MEDIA SCHEMAS
# ========================

class MediaOut(BaseModel):
    """Media output schema"""
    id: int
    user_id: int
    post_id: Optional[int] = None
    filename: str
    file_url: Optional[str] = None
    media_type: str
    mime_type: str
    file_size: int
    width: Optional[int] = None
    height: Optional[int] = None
    duration: Optional[float] = None
    thumbnail_url: Optional[str] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


class MediaListOut(BaseModel):
    """Media list with pagination"""
    media: List[MediaOut]
    total: int
    page: int
    page_size: int


# ========================
# TAG SCHEMAS
# ========================

class TagCreate(BaseModel):
    """Create a tag"""
    name: str
    color: Optional[str] = None
    description: Optional[str] = None


class TagOut(BaseModel):
    """Tag output"""
    id: int
    name: str
    color: Optional[str] = None
    usage_count: int = 0
    created_at: datetime
    
    class Config:
        from_attributes = True


# ========================
# COMMENT SCHEMAS
# ========================

class CommentOut(BaseModel):
    """Comment output"""
    id: int
    post_id: int
    external_comment_id: Optional[str] = None
    author_name: str
    author_username: Optional[str] = None
    author_avatar: Optional[str] = None
    content: str
    likes_count: int = 0
    replies_count: int = 0
    is_reply: bool = False
    commented_at: datetime
    created_at: datetime
    
    class Config:
        from_attributes = True
