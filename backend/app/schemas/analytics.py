"""
Analytics Pydantic schemas
"""
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime, date


# ========================
# ANALYTICS SCHEMAS
# ========================

class AnalyticsMetrics(BaseModel):
    """Basic analytics metrics"""
    impressions: int = 0
    reach: int = 0
    views: int = 0
    likes: int = 0
    comments: int = 0
    shares: int = 0
    saves: int = 0
    clicks: int = 0
    engagement_rate: float = 0.0
    click_through_rate: float = 0.0


class AnalyticsOut(AnalyticsMetrics):
    """Analytics output"""
    id: int
    post_id: Optional[int] = None
    social_account_id: int
    date: datetime
    period: str
    followers_gained: int = 0
    followers_lost: int = 0
    total_followers: int = 0
    created_at: datetime
    
    class Config:
        from_attributes = True


class PostAnalyticsOut(BaseModel):
    """Post-specific analytics"""
    post_id: int
    total_metrics: AnalyticsMetrics
    platform_breakdown: List[Dict[str, Any]]
    performance_over_time: List[Dict[str, Any]]


class AccountAnalyticsOut(BaseModel):
    """Account-specific analytics"""
    social_account_id: int
    platform: str
    username: str
    date_range: Dict[str, date]
    metrics: AnalyticsMetrics
    follower_growth: List[Dict[str, Any]]
    top_posts: List[Dict[str, Any]]


class AnalyticsOverview(BaseModel):
    """Analytics overview/dashboard"""
    total_posts: int
    total_views: int
    total_engagement: int
    avg_engagement_rate: float
    top_performing_posts: List[Dict[str, Any]]
    platform_performance: List[Dict[str, Any]]
    recent_analytics: List[AnalyticsOut]


# ========================
# NOTIFICATION SCHEMAS
# ========================

class NotificationOut(BaseModel):
    """Notification output"""
    id: int
    user_id: int
    notification_type: str
    title: str
    message: str
    is_read: bool
    read_at: Optional[datetime] = None
    action_url: Optional[str] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


class NotificationListOut(BaseModel):
    """Notification list"""
    notifications: List[NotificationOut]
    total: int
    unread_count: int


class NotificationMarkRead(BaseModel):
    """Mark notifications as read"""
    notification_ids: List[int]


# ========================
# QUEUE SCHEMAS
# ========================

class QueueItemOut(BaseModel):
    """Queue item output"""
    id: int
    post_id: int
    platform_id: int
    platform_name: str
    status: str
    scheduled_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    retry_count: int = 0
    error_message: Optional[str] = None
    worker_id: Optional[str] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


class QueueListOut(BaseModel):
    """Queue list"""
    items: List[QueueItemOut]
    total: int
    pending: int
    processing: int
    failed: int
