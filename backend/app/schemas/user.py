"""
User-related Pydantic schemas for API validation
"""
from pydantic import BaseModel, EmailStr, Field, validator
from typing import Optional, List
from datetime import datetime
from enum import Enum


class UserRoleEnum(str, Enum):
    ADMIN = "admin"
    MANAGER = "manager"
    EDITOR = "editor"
    VIEWER = "viewer"


# ========================
# USER SCHEMAS
# ========================

class UserBase(BaseModel):
    """Base user schema"""
    email: EmailStr
    name: Optional[str] = None


class UserCreate(UserBase):
    """Schema for creating a user (signup)"""
    password: str = Field(..., min_length=8, description="Password must be at least 8 characters")
    
    @validator('password')
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        if not any(char.isdigit() for char in v):
            raise ValueError('Password must contain at least one digit')
        if not any(char.isupper() for char in v):
            raise ValueError('Password must contain at least one uppercase letter')
        return v


class UserUpdate(BaseModel):
    """Schema for updating user information"""
    name: Optional[str] = None
    avatar_url: Optional[str] = None
    two_factor_enabled: Optional[bool] = None


class UserOut(UserBase):
    """User output schema (excludes password)"""
    id: int
    avatar_url: Optional[str] = None
    is_active: bool
    is_superuser: bool
    email_verified: bool
    two_factor_enabled: bool
    last_login: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class UserListOut(BaseModel):
    """User list with pagination"""
    users: List[UserOut]
    total: int
    page: int
    page_size: int


# ========================
# AUTHENTICATION SCHEMAS
# ========================

class SignupIn(BaseModel):
    """Signup request"""
    email: EmailStr
    password: str = Field(..., min_length=8)
    name: Optional[str] = None
    organization_name: Optional[str] = None  # Create org during signup


class LoginIn(BaseModel):
    """Login request"""
    email: EmailStr
    password: str


class LoginOut(BaseModel):
    """Login response"""
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class PasswordResetRequest(BaseModel):
    """Request password reset"""
    email: EmailStr


class PasswordResetConfirm(BaseModel):
    """Confirm password reset"""
    token: str
    new_password: str = Field(..., min_length=8)


class ChangePassword(BaseModel):
    """Change password (authenticated user)"""
    current_password: str
    new_password: str = Field(..., min_length=8)


# ========================
# ORGANIZATION SCHEMAS
# ========================

class OrganizationBase(BaseModel):
    """Base organization schema"""
    name: str
    slug: str
    description: Optional[str] = None
    logo_url: Optional[str] = None


class OrganizationCreate(OrganizationBase):
    """Create organization"""
    plan: str = "free"


class OrganizationUpdate(BaseModel):
    """Update organization"""
    name: Optional[str] = None
    description: Optional[str] = None
    logo_url: Optional[str] = None
    plan: Optional[str] = None


class OrganizationOut(OrganizationBase):
    """Organization output"""
    id: int
    plan: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


# ========================
# TEAM MEMBER SCHEMAS
# ========================

class TeamMemberBase(BaseModel):
    """Base team member schema"""
    user_id: int
    organization_id: int
    role: UserRoleEnum


class TeamMemberCreate(BaseModel):
    """Invite team member"""
    email: EmailStr
    role: UserRoleEnum = UserRoleEnum.VIEWER
    organization_id: int


class TeamMemberUpdate(BaseModel):
    """Update team member"""
    role: Optional[UserRoleEnum] = None
    status: Optional[str] = None  # active, suspended


class TeamMemberOut(BaseModel):
    """Team member output"""
    id: int
    user_id: int
    organization_id: int
    role: UserRoleEnum
    status: str
    joined_at: datetime
    
    # User details
    user_email: str
    user_name: Optional[str] = None
    user_avatar: Optional[str] = None
    
    class Config:
        from_attributes = True


class TeamMemberListOut(BaseModel):
    """Team member list"""
    members: List[TeamMemberOut]
    total: int
