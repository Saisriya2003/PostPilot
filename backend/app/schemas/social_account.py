"""
Social account Pydantic schemas
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


class PlatformTypeEnum(str, Enum):
    INSTAGRAM = "instagram"
    FACEBOOK = "facebook"
    TWITTER = "twitter"
    LINKEDIN = "linkedin"
    YOUTUBE = "youtube"
    TIKTOK = "tiktok"


# ========================
# PLATFORM SCHEMAS
# ========================

class PlatformOut(BaseModel):
    """Platform output"""
    id: int
    name: str
    platform_type: PlatformTypeEnum
    icon: Optional[str] = None
    color: Optional[str] = None
    is_active: bool
    
    class Config:
        from_attributes = True


# ========================
# SOCIAL ACCOUNT SCHEMAS
# ========================

class SocialAccountConnect(BaseModel):
    """Connect a social account"""
    platform_id: int
    organization_id: Optional[int] = None
    code: Optional[str] = None  # OAuth authorization code
    redirect_uri: Optional[str] = None


class SocialAccountUpdate(BaseModel):
    """Update social account"""
    is_active: Optional[bool] = None


class SocialAccountOut(BaseModel):
    """Social account output (excludes sensitive tokens)"""
    id: int
    user_id: int
    organization_id: Optional[int] = None
    platform_id: int
    platform_name: str
    platform_type: str
    platform_color: Optional[str] = None
    account_id: str
    username: str
    display_name: Optional[str] = None
    avatar_url: Optional[str] = None
    followers_count: int = 0
    is_active: bool
    is_connected: bool
    last_synced: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class SocialAccountListOut(BaseModel):
    """Social account list"""
    accounts: List[SocialAccountOut]
    total: int


# ========================
# OAUTH SCHEMAS
# ========================

class OAuthAuthorizationURL(BaseModel):
    """OAuth authorization URL response"""
    authorization_url: str
    state: str


class OAuthCallback(BaseModel):
    """OAuth callback data"""
    code: str
    state: str
    platform: str


# ========================
# NORMALIZED DESTINATION SCHEMAS
# ========================

class NormalizedDestination(BaseModel):
    """Normalized publishing destination across all social media providers"""
    provider: str
    destination_type: str  # e.g., 'page', 'professional_account', 'channel', 'person', 'organization'
    external_id: str
    name: str
    username: Optional[str] = None
    avatar_url: Optional[str] = None
    followers_count: int = 0
    parent_id: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class DestinationsResponse(BaseModel):
    """Response containing normalized destinations for user selection"""
    temp_id: str
    provider: str
    destinations: List[NormalizedDestination]


class SaveSelectedAccountsRequest(BaseModel):
    """Request payload to save selected accounts from an OAuth transaction"""
    temp_id: str
    selected_ids: List[str]

