"""
SQLAlchemy models for PostgreSQL database
"""
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Text, Boolean, DateTime, ForeignKey,
    Table, Float, Enum, JSON, UniqueConstraint, Index
)
from sqlalchemy.orm import declarative_base, relationship
import enum

Base = declarative_base()

# ========================
# ENUMS
# ========================

class UserRoleEnum(str, enum.Enum):
    SUPER_ADMIN = "super_admin"
    ADMIN = "admin"
    EDITOR = "editor"
    PUBLISHER = "publisher"
    ANALYST = "analyst"

class PostStatusEnum(str, enum.Enum):
    DRAFT = "draft"
    SCHEDULED = "scheduled"
    PUBLISHED = "published"
    FAILED = "failed"
    ARCHIVED = "archived"

class PlatformTypeEnum(str, enum.Enum):
    INSTAGRAM = "instagram"
    FACEBOOK = "facebook"
    TWITTER = "twitter"
    LINKEDIN = "linkedin"
    YOUTUBE = "youtube"
    TIKTOK = "tiktok"

class MediaTypeEnum(str, enum.Enum):
    IMAGE = "image"
    VIDEO = "video"
    GIF = "gif"
    DOCUMENT = "document"

class QueueStatusEnum(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRYING = "retrying"

class NotificationTypeEnum(str, enum.Enum):
    POST_PUBLISHED = "post_published"
    POST_FAILED = "post_failed"
    POST_SCHEDULED = "post_scheduled"
    COMMENT_RECEIVED = "comment_received"
    ACCOUNT_CONNECTED = "account_connected"
    ACCOUNT_DISCONNECTED = "account_disconnected"
    TEAM_INVITE = "team_invite"
    ANALYTICS_REPORT = "analytics_report"

# ========================
# ASSOCIATION TABLES
# ========================

# Many-to-many: Post <-> Tag
post_tags = Table(
    'post_tags',
    Base.metadata,
    Column('post_id', Integer, ForeignKey('posts.id', ondelete='CASCADE'), primary_key=True),
    Column('tag_id', Integer, ForeignKey('tags.id', ondelete='CASCADE'), primary_key=True),
    Column('created_at', DateTime, default=datetime.utcnow),
)

# Many-to-many: User <-> Organization (through TeamMember with role)
# Defined separately in TeamMember model

# ========================
# CORE MODELS
# ========================

class User(Base):
    """User accounts with authentication"""
    __tablename__ = 'users'

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    name = Column(String(255), nullable=True)
    avatar_url = Column(String(500), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    is_superuser = Column(Boolean, default=False, nullable=False)
    email_verified = Column(Boolean, default=False, nullable=False)
    must_change_password = Column(Boolean, default=False, nullable=False)
    two_factor_enabled = Column(Boolean, default=False, nullable=False)
    two_factor_secret = Column(String(255), nullable=True)
    last_login = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    posts = relationship("Post", back_populates="user", cascade="all, delete-orphan")
    social_accounts = relationship("SocialAccount", back_populates="user", cascade="all, delete-orphan")
    media = relationship("Media", back_populates="user", cascade="all, delete-orphan")
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")
    team_memberships = relationship("TeamMember", foreign_keys="[TeamMember.user_id]", back_populates="user", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="user", cascade="all, delete-orphan")
    auth_sessions = relationship("AuthSession", back_populates="user", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<User(id={self.id}, email='{self.email}', name='{self.name}')>"


class Organization(Base):
    """Organizations/workspaces for team collaboration"""
    __tablename__ = 'organizations'

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    slug = Column(String(255), unique=True, nullable=False, index=True)
    description = Column(Text, nullable=True)
    logo_url = Column(String(500), nullable=True)
    plan = Column(String(50), default="free", nullable=False)  # free, pro, enterprise
    status = Column(String(50), default="active", nullable=False)  # pending, active, suspended, archived, disabled
    settings = Column(JSON, nullable=True)
    quotas = Column(JSON, nullable=True)
    created_by_id = Column(Integer, ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    created_by = relationship("User", foreign_keys=[created_by_id])

    # Relationships
    team_members = relationship("TeamMember", back_populates="organization", cascade="all, delete-orphan")
    posts = relationship("Post", back_populates="organization", cascade="all, delete-orphan")
    social_accounts = relationship("SocialAccount", back_populates="organization", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Organization(id={self.id}, name='{self.name}', slug='{self.slug}')>"


class TeamMember(Base):
    """Team members within organizations with roles"""
    __tablename__ = 'team_members'

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    organization_id = Column(Integer, ForeignKey('organizations.id', ondelete='CASCADE'), nullable=False)
    role = Column(String(50), default="editor", nullable=False)
    status = Column(String(50), default="active", nullable=False)  # active, invited, suspended
    invited_by = Column(Integer, ForeignKey('users.id'), nullable=True)
    joined_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    user = relationship("User", foreign_keys=[user_id], back_populates="team_memberships")
    inviter = relationship("User", foreign_keys=[invited_by])
    organization = relationship("Organization", back_populates="team_members")

    # Constraints
    __table_args__ = (
        UniqueConstraint('user_id', 'organization_id', name='unique_user_org'),
        Index('idx_team_org_user', 'organization_id', 'user_id'),
    )

    def __repr__(self):
        return f"<TeamMember(user_id={self.user_id}, org_id={self.organization_id}, role='{self.role}')>"


class Platform(Base):
    """Social media platforms"""
    __tablename__ = 'platforms'

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)  # Instagram, Facebook, etc.
    platform_type = Column(Enum(PlatformTypeEnum), unique=True, nullable=False)
    icon = Column(String(50), nullable=True)
    color = Column(String(20), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    api_version = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    social_accounts = relationship("SocialAccount", back_populates="platform", cascade="all, delete-orphan")
    post_platforms = relationship("PostPlatform", back_populates="platform", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Platform(id={self.id}, name='{self.name}', type='{self.platform_type}')>"


class SocialAccount(Base):
    """Connected social media accounts"""
    __tablename__ = 'social_accounts'

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    organization_id = Column(Integer, ForeignKey('organizations.id', ondelete='CASCADE'), nullable=True)
    platform_id = Column(Integer, ForeignKey('platforms.id', ondelete='CASCADE'), nullable=False)
    
    # Account details
    account_id = Column(String(255), nullable=False)  # Platform-specific account ID
    username = Column(String(255), nullable=False)
    display_name = Column(String(255), nullable=True)
    avatar_url = Column(Text, nullable=True)
    followers_count = Column(Integer, default=0, nullable=False)
    
    # OAuth tokens
    access_token = Column(Text, nullable=False)
    refresh_token = Column(Text, nullable=True)
    token_expires_at = Column(DateTime, nullable=True)
    
    # Status
    is_active = Column(Boolean, default=True, nullable=False)
    is_connected = Column(Boolean, default=True, nullable=False)
    last_synced = Column(DateTime, nullable=True)
    deleted_at = Column(DateTime(timezone=True), nullable=True, index=True)
    
    # Metadata
    account_metadata = Column(JSON, nullable=True)  # Additional platform-specific data
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    user = relationship("User", back_populates="social_accounts")
    organization = relationship("Organization", back_populates="social_accounts")
    platform = relationship("Platform", back_populates="social_accounts")
    post_platforms = relationship("PostPlatform", back_populates="social_account", cascade="all, delete-orphan")
    analytics = relationship("Analytics", back_populates="social_account", cascade="all, delete-orphan")

    # Constraints
    __table_args__ = (
        UniqueConstraint('platform_id', 'account_id', name='unique_platform_account'),
        Index('idx_social_user_platform', 'user_id', 'platform_id'),
    )

    def __repr__(self):
        return f"<SocialAccount(id={self.id}, username='{self.username}', platform_id={self.platform_id})>"


class Post(Base):
    """Social media posts"""
    __tablename__ = 'posts'

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    organization_id = Column(Integer, ForeignKey('organizations.id', ondelete='CASCADE'), nullable=True)
    
    # Content
    title = Column(String(500), nullable=True)
    caption = Column(Text, nullable=False)
    content = Column(Text, nullable=True)  # Additional content/description
    
    # Status
    status = Column(Enum(PostStatusEnum), default=PostStatusEnum.DRAFT, nullable=False, index=True)
    
    # Publishing
    published_at = Column(DateTime, nullable=True)
    scheduled_for = Column(DateTime, nullable=True, index=True)
    
    # Engagement metrics (aggregated from platforms)
    total_views = Column(Integer, default=0, nullable=False)
    total_likes = Column(Integer, default=0, nullable=False)
    total_comments = Column(Integer, default=0, nullable=False)
    total_shares = Column(Integer, default=0, nullable=False)
    engagement_rate = Column(Float, default=0.0, nullable=False)
    
    # Metadata
    post_metadata = Column(JSON, nullable=True)  # Video analysis, AI suggestions, etc.
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    user = relationship("User", back_populates="posts")
    organization = relationship("Organization", back_populates="posts")
    post_platforms = relationship("PostPlatform", back_populates="post", cascade="all, delete-orphan")
    media = relationship("Media", back_populates="post", cascade="all, delete-orphan")
    schedules = relationship("Schedule", back_populates="post", cascade="all, delete-orphan")
    analytics = relationship("Analytics", back_populates="post", cascade="all, delete-orphan")
    tags = relationship("Tag", secondary=post_tags, back_populates="posts")
    comments = relationship("Comment", back_populates="post", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Post(id={self.id}, title='{self.title}', status='{self.status}')>"


class PostPlatform(Base):
    """Posts published to specific platforms (many-to-many with additional data)"""
    __tablename__ = 'post_platforms'

    id = Column(Integer, primary_key=True, index=True)
    post_id = Column(Integer, ForeignKey('posts.id', ondelete='CASCADE'), nullable=False)
    platform_id = Column(Integer, ForeignKey('platforms.id', ondelete='CASCADE'), nullable=False)
    social_account_id = Column(Integer, ForeignKey('social_accounts.id', ondelete='CASCADE'), nullable=False)
    
    # Platform-specific post ID
    external_post_id = Column(String(255), nullable=True)  # ID from the platform
    external_url = Column(String(500), nullable=True)  # URL to the post on the platform
    
    # Status
    status = Column(Enum(PostStatusEnum), default=PostStatusEnum.SCHEDULED, nullable=False)
    published_at = Column(DateTime, nullable=True)
    
    # Platform-specific engagement
    views = Column(Integer, default=0, nullable=False)
    likes = Column(Integer, default=0, nullable=False)
    comments = Column(Integer, default=0, nullable=False)
    shares = Column(Integer, default=0, nullable=False)
    
    # Error tracking
    error_message = Column(Text, nullable=True)
    retry_count = Column(Integer, default=0, nullable=False)
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    post = relationship("Post", back_populates="post_platforms")
    platform = relationship("Platform", back_populates="post_platforms")
    social_account = relationship("SocialAccount", back_populates="post_platforms")

    # Constraints
    __table_args__ = (
        Index('idx_post_platform', 'post_id', 'platform_id'),
        Index('idx_platform_status', 'platform_id', 'status'),
    )

    def __repr__(self):
        return f"<PostPlatform(post_id={self.post_id}, platform_id={self.platform_id}, status='{self.status}')>"


class Media(Base):
    """Media files (images, videos, documents)"""
    __tablename__ = 'media'

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    post_id = Column(Integer, ForeignKey('posts.id', ondelete='SET NULL'), nullable=True)
    
    # File details
    filename = Column(String(500), nullable=False)
    original_filename = Column(String(500), nullable=False)
    file_path = Column(String(1000), nullable=False)  # Path or URL to file
    file_url = Column(String(1000), nullable=True)  # Public URL
    
    # File metadata
    media_type = Column(Enum(MediaTypeEnum), nullable=False)
    mime_type = Column(String(100), nullable=False)
    file_size = Column(Integer, nullable=False)  # Size in bytes
    width = Column(Integer, nullable=True)
    height = Column(Integer, nullable=True)
    duration = Column(Float, nullable=True)  # For videos in seconds
    
    # Thumbnail
    thumbnail_url = Column(String(1000), nullable=True)
    
    # Storage
    storage_provider = Column(String(50), default="local", nullable=False)  # local, s3, cloudinary
    storage_key = Column(String(500), nullable=True)  # Key/path in storage provider
    
    # Metadata
    media_metadata = Column(JSON, nullable=True)  # Video analysis, EXIF data, etc.
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    user = relationship("User", back_populates="media")
    post = relationship("Post", back_populates="media")

    # Indexes
    __table_args__ = (
        Index('idx_media_user_type', 'user_id', 'media_type'),
        Index('idx_media_post', 'post_id'),
    )

    def __repr__(self):
        return f"<Media(id={self.id}, filename='{self.filename}', type='{self.media_type}')>"


class Schedule(Base):
    """Post scheduling information"""
    __tablename__ = 'schedules'

    id = Column(Integer, primary_key=True, index=True)
    post_id = Column(Integer, ForeignKey('posts.id', ondelete='CASCADE'), nullable=False)
    social_account_id = Column(Integer, ForeignKey('social_accounts.id', ondelete='CASCADE'), nullable=True)
    
    # Scheduling
    scheduled_at = Column(DateTime, nullable=False, index=True)
    timezone = Column(String(50), default="UTC", nullable=False)
    
    # Status
    is_sent = Column(Boolean, default=False, nullable=False)
    sent_at = Column(DateTime, nullable=True)
    
    # Retry logic
    retry_count = Column(Integer, default=0, nullable=False)
    max_retries = Column(Integer, default=3, nullable=False)
    last_retry_at = Column(DateTime, nullable=True)
    
    # Error tracking
    error_message = Column(Text, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    post = relationship("Post", back_populates="schedules")
    social_account = relationship("SocialAccount")

    # Indexes
    __table_args__ = (
        Index('idx_schedule_time_sent', 'scheduled_at', 'is_sent'),
    )

    def __repr__(self):
        return f"<Schedule(id={self.id}, post_id={self.post_id}, social_account_id={self.social_account_id}, scheduled_at={self.scheduled_at})>"


class Analytics(Base):
    """Analytics and performance metrics"""
    __tablename__ = 'analytics'

    id = Column(Integer, primary_key=True, index=True)
    post_id = Column(Integer, ForeignKey('posts.id', ondelete='CASCADE'), nullable=True)
    social_account_id = Column(Integer, ForeignKey('social_accounts.id', ondelete='CASCADE'), nullable=False)
    
    # Time period
    date = Column(DateTime, nullable=False, index=True)
    period = Column(String(20), default="daily", nullable=False)  # daily, weekly, monthly
    
    # Engagement metrics
    impressions = Column(Integer, default=0, nullable=False)
    reach = Column(Integer, default=0, nullable=False)
    views = Column(Integer, default=0, nullable=False)
    likes = Column(Integer, default=0, nullable=False)
    comments = Column(Integer, default=0, nullable=False)
    shares = Column(Integer, default=0, nullable=False)
    saves = Column(Integer, default=0, nullable=False)
    clicks = Column(Integer, default=0, nullable=False)
    
    # Calculated metrics
    engagement_rate = Column(Float, default=0.0, nullable=False)
    click_through_rate = Column(Float, default=0.0, nullable=False)
    
    # Follower metrics
    followers_gained = Column(Integer, default=0, nullable=False)
    followers_lost = Column(Integer, default=0, nullable=False)
    total_followers = Column(Integer, default=0, nullable=False)
    
    # Additional metrics
    analytics_metadata = Column(JSON, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    post = relationship("Post", back_populates="analytics")
    social_account = relationship("SocialAccount", back_populates="analytics")

    # Constraints
    __table_args__ = (
        Index('idx_analytics_account_date', 'social_account_id', 'date'),
        Index('idx_analytics_post_date', 'post_id', 'date'),
    )

    def __repr__(self):
        return f"<Analytics(id={self.id}, post_id={self.post_id}, date={self.date})>"


class Tag(Base):
    """Tags/hashtags for organizing posts"""
    __tablename__ = 'tags'

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False, index=True)
    color = Column(String(20), nullable=True)
    description = Column(Text, nullable=True)
    usage_count = Column(Integer, default=0, nullable=False)
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    posts = relationship("Post", secondary=post_tags, back_populates="tags")

    def __repr__(self):
        return f"<Tag(id={self.id}, name='{self.name}')>"


class Notification(Base):
    """User notifications"""
    __tablename__ = 'notifications'

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    
    # Notification details
    notification_type = Column(Enum(NotificationTypeEnum), nullable=False)
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    
    # Status
    is_read = Column(Boolean, default=False, nullable=False, index=True)
    read_at = Column(DateTime, nullable=True)
    
    # Link/action
    action_url = Column(String(500), nullable=True)
    
    # Related entities
    related_entity_type = Column(String(50), nullable=True)  # post, comment, account, etc.
    related_entity_id = Column(Integer, nullable=True)
    
    # Metadata
    notification_metadata = Column(JSON, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    # Relationships
    user = relationship("User", back_populates="notifications")

    # Indexes
    __table_args__ = (
        Index('idx_notification_user_read', 'user_id', 'is_read'),
        Index('idx_notification_type', 'notification_type'),
    )

    def __repr__(self):
        return f"<Notification(id={self.id}, user_id={self.user_id}, type='{self.notification_type}')>"


class QueueItem(Base):
    """Publishing queue for managing post publishing tasks"""
    __tablename__ = 'queue_items'

    id = Column(Integer, primary_key=True, index=True)
    post_id = Column(Integer, ForeignKey('posts.id', ondelete='CASCADE'), nullable=False)
    platform_id = Column(Integer, ForeignKey('platforms.id', ondelete='CASCADE'), nullable=False)
    
    # Queue details
    status = Column(Enum(QueueStatusEnum), default=QueueStatusEnum.PENDING, nullable=False, index=True)
    priority = Column(Integer, default=0, nullable=False)  # Higher number = higher priority
    
    # Worker info
    worker_id = Column(String(255), nullable=True)
    locked_at = Column(DateTime, nullable=True)
    locked_by = Column(String(255), nullable=True)
    
    # Execution
    scheduled_at = Column(DateTime, nullable=False, index=True)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    
    # Retry logic
    retry_count = Column(Integer, default=0, nullable=False)
    max_retries = Column(Integer, default=3, nullable=False)
    
    # Error tracking
    error_message = Column(Text, nullable=True)
    error_details = Column(JSON, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Indexes
    __table_args__ = (
        Index('idx_queue_status_scheduled', 'status', 'scheduled_at'),
        Index('idx_queue_post', 'post_id'),
    )

    def __repr__(self):
        return f"<QueueItem(id={self.id}, post_id={self.post_id}, status='{self.status}')>"


class Comment(Base):
    """Comments on posts (synced from platforms)"""
    __tablename__ = 'comments'

    id = Column(Integer, primary_key=True, index=True)
    post_id = Column(Integer, ForeignKey('posts.id', ondelete='CASCADE'), nullable=False)
    
    # Comment details
    external_comment_id = Column(String(255), nullable=True)  # Platform's comment ID
    author_name = Column(String(255), nullable=False)
    author_username = Column(String(255), nullable=True)
    author_avatar = Column(String(500), nullable=True)
    
    # Content
    content = Column(Text, nullable=False)
    
    # Engagement
    likes_count = Column(Integer, default=0, nullable=False)
    replies_count = Column(Integer, default=0, nullable=False)
    
    # Status
    is_reply = Column(Boolean, default=False, nullable=False)
    parent_comment_id = Column(Integer, ForeignKey('comments.id', ondelete='SET NULL'), nullable=True)
    
    # Moderation
    is_hidden = Column(Boolean, default=False, nullable=False)
    is_spam = Column(Boolean, default=False, nullable=False)
    
    # Timestamps
    commented_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    post = relationship("Post", back_populates="comments")
    replies = relationship("Comment", backref="parent", remote_side=[id])

    # Indexes
    __table_args__ = (
        Index('idx_comment_post', 'post_id'),
        Index('idx_comment_parent', 'parent_comment_id'),
    )

    def __repr__(self):
        return f"<Comment(id={self.id}, post_id={self.post_id}, author='{self.author_name}')>"


class AuditLog(Base):
    """Audit log for tracking user actions"""
    __tablename__ = 'audit_logs'

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    
    # Action details
    action = Column(String(100), nullable=False, index=True)  # create_post, delete_user, etc.
    entity_type = Column(String(50), nullable=False)  # post, user, account, etc.
    entity_id = Column(Integer, nullable=True)
    
    # Request details
    ip_address = Column(String(50), nullable=True)
    user_agent = Column(String(500), nullable=True)
    
    # Changes
    old_values = Column(JSON, nullable=True)
    new_values = Column(JSON, nullable=True)
    
    # Additional context
    additional_metadata = Column(JSON, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    # Relationships
    user = relationship("User", back_populates="audit_logs")

    # Indexes
    __table_args__ = (
        Index('idx_audit_user_action', 'user_id', 'action'),
        Index('idx_audit_entity', 'entity_type', 'entity_id'),
        Index('idx_audit_created', 'created_at'),
    )

    def __repr__(self):
        return f"<AuditLog(id={self.id}, user_id={self.user_id}, action='{self.action}')>"


class Invitation(Base):
    """Team invitations for organizations/workspaces"""
    __tablename__ = 'invitations'

    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey('organizations.id', ondelete='CASCADE'), nullable=False)
    email = Column(String(255), nullable=False, index=True)
    role = Column(String(50), nullable=False)
    token_hash = Column(String(255), nullable=False, unique=True, index=True)
    invited_by_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    status = Column(String(50), default="pending", nullable=False)  # pending, accepted, expired, revoked
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    organization = relationship("Organization")
    invited_by = relationship("User")

    __table_args__ = (
        Index('idx_invitation_org_email', 'organization_id', 'email'),
    )

    def __repr__(self):
        return f"<Invitation(id={self.id}, email='{self.email}', role='{self.role}')>"


class AuthSession(Base):
    """Database-backed refresh sessions for opaque refresh token management and rotation security"""
    __tablename__ = 'auth_sessions'

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    refresh_token_hash = Column(String(64), unique=True, nullable=False, index=True)
    session_family_id = Column(String(64), nullable=False, index=True)
    parent_session_id = Column(Integer, ForeignKey('auth_sessions.id', ondelete='SET NULL'), nullable=True)
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    last_used_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    revoked_at = Column(DateTime, nullable=True)
    revoked_reason = Column(String(255), nullable=True)
    device_name = Column(String(255), nullable=True)
    user_agent = Column(String(500), nullable=True)
    ip_address = Column(String(45), nullable=True)

    # Relationships
    user = relationship("User", back_populates="auth_sessions")
    parent_session = relationship("AuthSession", remote_side=[id])

    __table_args__ = (
        Index('ix_auth_sessions_user_revoked', 'user_id', 'revoked_at'),
    )

    def __repr__(self):
        return f"<AuthSession(id={self.id}, user_id={self.user_id}, family='{self.session_family_id}', revoked={self.revoked_at is not None})>"


