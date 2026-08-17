"""
MongoDB schemas for unstructured data
MongoDB is used for:
- Video analysis results
- AI-generated content
- Large JSON data
- Logs and events
- Analytics time-series data
"""
import logging
from datetime import datetime
from typing import List, Dict, Optional, Any
from pydantic import BaseModel, Field, ConfigDict
from enum import Enum

# ========================
# VIDEO ANALYSIS SCHEMAS
# ========================

class VideoAnalysisResult(BaseModel):
    """Complete video analysis results stored in MongoDB"""
    
    # Identifiers
    video_id: str = Field(..., description="Unique video identifier")
    post_id: Optional[int] = Field(None, description="Related post ID from PostgreSQL")
    user_id: int = Field(..., description="User who uploaded the video")
    
    # File info
    filename: str
    file_size: int
    duration_seconds: float
    width: Optional[int] = None
    height: Optional[int] = None
    
    # Visual analysis
    frames_extracted: int
    frames_analyzed: int
    frame_descriptions: List[Dict[str, Any]] = Field(default_factory=list)
    key_frames: List[Dict[str, Any]] = Field(default_factory=list)
    detected_objects: List[str] = Field(default_factory=list)
    on_screen_text: List[str] = Field(default_factory=list)
    
    # Audio transcription
    transcription: Dict[str, Any] = Field(
        default_factory=dict,
        description="Full transcription with speaker diarization"
    )
    # Structure: {
    #   "full_text": str,
    #   "language": str,
    #   "duration": float,
    #   "speaker_segments": List[Dict],
    #   "formatted_transcript": str,
    #   "summary": Dict
    # }
    
    # AI-generated content
    captions: List[Dict[str, Any]] = Field(default_factory=list)
    # Structure: [{"caption": str, "tone": str, "score": float}]
    
    hashtags: List[str] = Field(default_factory=list)
    title_suggestions: List[str] = Field(default_factory=list)
    cta_suggestions: List[str] = Field(default_factory=list)
    emoji_suggestions: List[str] = Field(default_factory=list)
    
    # Metadata
    processing_time_seconds: Optional[float] = None
    ai_model_versions: Dict[str, str] = Field(default_factory=dict)
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class SpeakerSegment(BaseModel):
    """Speaker segment from diarization"""
    speaker_id: str
    start_time: float
    end_time: float
    text: str
    confidence: Optional[float] = None


class FrameAnalysis(BaseModel):
    """Individual frame analysis"""
    frame_number: int
    timestamp_seconds: float
    description: str
    objects: List[str] = Field(default_factory=list)
    text_detected: List[str] = Field(default_factory=list)
    scene_type: Optional[str] = None
    confidence_scores: Dict[str, float] = Field(default_factory=dict)


# ========================
# CAPTION GENERATION SCHEMAS
# ========================

class CaptionGenerationHistory(BaseModel):
    """History of caption generations for analytics"""
    
    history_id: str = Field(..., description="Unique history identifier")
    user_id: int
    post_id: Optional[int] = None
    
    # Input
    media_type: str  # video, image, text
    tone: str  # Professional, Casual, etc.
    mode: str  # generate, rewrite
    existing_caption: Optional[str] = None
    
    # Context used
    video_analysis_id: Optional[str] = None
    media_urls: List[str] = Field(default_factory=list)
    
    # Generated outputs
    generated_captions: List[Dict[str, Any]] = Field(default_factory=list)
    # Structure: [{"caption": str, "score": float, "selected": bool}]
    
    hashtags: List[str] = Field(default_factory=list)
    cta: str = ""
    emojis: List[str] = Field(default_factory=list)
    
    # Metadata
    generation_time_ms: Optional[int] = None
    model_used: Optional[str] = None
    
    # User feedback
    selected_caption: Optional[str] = None
    user_edited: bool = False
    final_caption: Optional[str] = None
    
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Pydantic v2 config: avoid protected namespace warnings and set JSON encoders
    model_config = ConfigDict(
        protected_namespaces=(),
        json_encoders={datetime: lambda v: v.isoformat()}
    )


# ========================
# ANALYTICS SCHEMAS
# ========================

class PostPerformanceSnapshot(BaseModel):
    """Time-series snapshots of post performance"""
    
    snapshot_id: str
    post_id: int
    platform: str
    
    # Metrics at this point in time
    timestamp: datetime
    hours_since_published: float
    
    # Engagement
    views: int = 0
    likes: int = 0
    comments: int = 0
    shares: int = 0
    saves: int = 0
    
    # Reach
    impressions: int = 0
    reach: int = 0
    
    # Calculated
    engagement_rate: float = 0.0
    
    # Growth rates
    views_growth_rate: Optional[float] = None
    engagement_growth_rate: Optional[float] = None
    
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class AudienceInsights(BaseModel):
    """Audience demographics and insights"""
    
    insights_id: str
    social_account_id: int
    platform: str
    
    # Time period
    period_start: datetime
    period_end: datetime
    
    # Demographics
    age_groups: Dict[str, int] = Field(default_factory=dict)
    # {"18-24": 1500, "25-34": 3200, ...}
    
    gender_distribution: Dict[str, int] = Field(default_factory=dict)
    # {"male": 4500, "female": 5500, ...}
    
    top_locations: List[Dict[str, Any]] = Field(default_factory=list)
    # [{"country": "US", "city": "New York", "count": 1200}, ...]
    
    # Activity patterns
    most_active_hours: List[int] = Field(default_factory=list)
    most_active_days: List[str] = Field(default_factory=list)
    
    # Device usage
    device_types: Dict[str, int] = Field(default_factory=dict)
    # {"mobile": 7000, "desktop": 2500, "tablet": 500}
    
    # Interests
    top_interests: List[str] = Field(default_factory=list)
    
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


# ========================
# CONTENT CALENDAR SCHEMAS
# ========================

class ContentCalendarEvent(BaseModel):
    """Calendar events and planning"""
    
    event_id: str
    organization_id: int
    user_id: int
    
    # Event details
    title: str
    description: Optional[str] = None
    event_type: str  # post, campaign, holiday, reminder
    
    # Timing
    start_date: datetime
    end_date: Optional[datetime] = None
    is_all_day: bool = False
    
    # Related entities
    related_post_ids: List[int] = Field(default_factory=list)
    related_campaign_id: Optional[str] = None
    
    # Platforms
    platforms: List[str] = Field(default_factory=list)
    
    # Tags and categories
    tags: List[str] = Field(default_factory=list)
    category: Optional[str] = None
    
    # Collaboration
    assigned_to: List[int] = Field(default_factory=list)
    
    # Status
    status: str = "planned"  # planned, in_progress, completed, cancelled
    
    # Metadata
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


# ========================
# AI MODEL SCHEMAS
# ========================

class AIModelUsage(BaseModel):
    """Track AI model usage for billing and monitoring"""
    
    usage_id: str
    user_id: int
    organization_id: Optional[int] = None
    
    # Model details
    model_name: str  # gemini-pro, whisper-large, etc.
    model_type: str  # vision, audio, text
    operation: str  # transcribe, analyze, generate
    
    # Usage metrics
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
    processing_time_ms: int
    
    # Cost estimation
    estimated_cost: Optional[float] = None
    
    # Request details
    request_id: str
    endpoint: str
    
    # Success/failure
    status: str  # success, error, timeout
    error_message: Optional[str] = None
    
    timestamp: datetime = Field(default_factory=datetime.utcnow)

    # Pydantic v2 config: avoid protected namespace warnings and set JSON encoders
    model_config = ConfigDict(
        protected_namespaces=(),
        json_encoders={datetime: lambda v: v.isoformat()}
    )


# ========================
# ERROR AND EVENT LOGS
# ========================

class ErrorLog(BaseModel):
    """Detailed error logging"""
    
    error_id: str
    user_id: Optional[int] = None
    
    # Error details
    error_type: str
    error_message: str
    error_code: Optional[str] = None
    stack_trace: Optional[str] = None
    
    # Context
    endpoint: str
    method: str
    request_data: Optional[Dict[str, Any]] = None
    
    # Environment
    user_agent: Optional[str] = None
    ip_address: Optional[str] = None
    
    # Resolution
    is_resolved: bool = False
    resolved_at: Optional[datetime] = None
    resolution_notes: Optional[str] = None
    
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class ActivityLog(BaseModel):
    """User and system activity logs"""
    
    activity_id: str
    user_id: Optional[int] = None
    organization_id: Optional[int] = None
    
    # Activity
    activity_type: str  # login, post_created, video_analyzed, etc.
    description: str
    
    # Context
    entity_type: Optional[str] = None
    entity_id: Optional[int] = None
    
    # Details
    details: Dict[str, Any] = Field(default_factory=dict)
    
    # Request info
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


# ========================
# HELPER FUNCTIONS
# ========================

def get_collection_names():
    """Get all MongoDB collection names"""
    return {
        "video_analysis": "video_analysis_results",
        "caption_history": "caption_generation_history",
        "post_performance": "post_performance_snapshots",
        "audience_insights": "audience_insights",
        "calendar_events": "content_calendar_events",
        "ai_usage": "ai_model_usage",
        "error_logs": "error_logs",
        "activity_logs": "activity_logs",
    }


def create_indexes(db):
    """
    Create MongoDB indexes for optimal query performance
    
    Usage:
        from app.database import get_mongo_db
        from app.models.mongo_schemas import create_indexes
        
        db = get_mongo_db()
        create_indexes(db)
    """
    collections = get_collection_names()
    
    # Video analysis indexes
    db[collections["video_analysis"]].create_index([("video_id", 1)], unique=True)
    db[collections["video_analysis"]].create_index([("user_id", 1), ("created_at", -1)])
    db[collections["video_analysis"]].create_index([("post_id", 1)])
    
    # Caption history indexes
    db[collections["caption_history"]].create_index([("history_id", 1)], unique=True)
    db[collections["caption_history"]].create_index([("user_id", 1), ("created_at", -1)])
    db[collections["caption_history"]].create_index([("post_id", 1)])
    
    # Post performance indexes
    db[collections["post_performance"]].create_index([("post_id", 1), ("timestamp", -1)])
    db[collections["post_performance"]].create_index([("platform", 1), ("timestamp", -1)])
    
    # Audience insights indexes
    db[collections["audience_insights"]].create_index([("social_account_id", 1), ("period_start", -1)])
    db[collections["audience_insights"]].create_index([("platform", 1)])
    
    # Calendar events indexes
    db[collections["calendar_events"]].create_index([("organization_id", 1), ("start_date", -1)])
    db[collections["calendar_events"]].create_index([("user_id", 1), ("start_date", -1)])
    db[collections["calendar_events"]].create_index([("event_type", 1)])
    
    # AI usage indexes
    db[collections["ai_usage"]].create_index([("user_id", 1), ("timestamp", -1)])
    db[collections["ai_usage"]].create_index([("organization_id", 1), ("timestamp", -1)])
    db[collections["ai_usage"]].create_index([("model_name", 1), ("timestamp", -1)])
    
    # Error logs indexes
    db[collections["error_logs"]].create_index([("error_type", 1), ("created_at", -1)])
    db[collections["error_logs"]].create_index([("is_resolved", 1), ("created_at", -1)])
    db[collections["error_logs"]].create_index([("user_id", 1)])
    
    # Activity logs indexes
    db[collections["activity_logs"]].create_index([("user_id", 1), ("timestamp", -1)])
    db[collections["activity_logs"]].create_index([("organization_id", 1), ("timestamp", -1)])
    db[collections["activity_logs"]].create_index([("activity_type", 1), ("timestamp", -1)])
    
    logging.getLogger(__name__).info("MongoDB indexes created successfully")
