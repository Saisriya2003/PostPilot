"""
Social accounts API endpoints for OAuth connection and management
"""
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Form, status
from fastapi.responses import RedirectResponse, JSONResponse, HTMLResponse
from sqlalchemy.orm import Session
from typing import Optional, Dict, Any
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
import logging
import os
import secrets
import inspect
import httpx
from datetime import datetime, timedelta

from app.database.connection import get_db
from app.models.base import SocialAccount, Platform, User, PlatformTypeEnum, TeamMember, Organization
from app.core import security
from app.schemas.social_account import (
    NormalizedDestination,
    DestinationsResponse,
    SaveSelectedAccountsRequest,
)
from app.integrations.youtube_client import YouTubeClient
from app.integrations.linkedin_client import LinkedInClient
from app.integrations.twitter_client import TwitterClient
from app.integrations.meta_client import MetaClient
from app.integrations.instagram_basic_client import InstagramBasicClient
from app.integrations.tiktok_client import TikTokClient

logger = logging.getLogger(__name__)
router = APIRouter()

# Store OAuth state and code_verifier with timestamp (in production, use Redis)
# Format: {state: {user_id, provider, code_verifier, created_at}}
oauth_state_store: Dict[str, Dict[str, Any]] = {}
oauth_temp_store: Dict[str, Dict[str, Any]] = {}


# Signed state serializer - ALL config from .env
_OAUTH_STATE_SECRET = os.getenv("OAUTH_STATE_SECRET") or os.getenv("SECRET_KEY")
_STATE_MAX_AGE_STR = os.getenv("OAUTH_STATE_MAX_AGE_SECONDS")

# Validate OAuth state config
if not _OAUTH_STATE_SECRET:
    logger.error("❌ OAUTH_STATE_SECRET and SECRET_KEY not set in .env! Using emergency fallback.")
    _OAUTH_STATE_SECRET = "dev-secret-CHANGE-THIS"

if not _STATE_MAX_AGE_STR:
    logger.warning("⚠️  OAUTH_STATE_MAX_AGE_SECONDS not set in .env, using 1800 (30 min)")
    _STATE_MAX_AGE = 1800
else:
    _STATE_MAX_AGE = int(_STATE_MAX_AGE_STR)

_state_serializer = URLSafeTimedSerializer(_OAUTH_STATE_SECRET)


def make_state_token(data: Dict[str, Any]) -> str:
    return _state_serializer.dumps(data)


def load_state_token(token: str) -> Dict[str, Any]:
    return _state_serializer.loads(token, max_age=_STATE_MAX_AGE)


def cleanup_expired_states():
    """Remove states and temp store items older than 30 minutes"""
    from datetime import datetime, timedelta
    cutoff_time = datetime.utcnow() - timedelta(minutes=30)
    
    expired_states = [
        state for state, data in oauth_state_store.items()
        if data.get("created_at", datetime.min) < cutoff_time
    ]
    
    for state in expired_states:
        oauth_state_store.pop(state, None)
        
    expired_temps = [
        temp_id for temp_id, data in oauth_temp_store.items()
        if data.get("created_at", datetime.min) < cutoff_time
    ]
    
    for temp_id in expired_temps:
        oauth_temp_store.pop(temp_id, None)
    
    if expired_states or expired_temps:
        logger.info(f"Cleaned up {len(expired_states)} expired OAuth states and {len(expired_temps)} temp store sessions")
    


def get_platform_app_id(platform: str) -> Optional[str]:
    """Return the configured OAuth App / Client ID for a platform (no secrets)."""
    platform = (platform or "").lower()
    if platform == "instagram":
        return os.getenv("INSTAGRAM_APP_ID") or os.getenv("META_APP_ID")
    if platform == "facebook":
        return os.getenv("FACEBOOK_APP_ID") or os.getenv("META_APP_ID")
    if platform == "youtube":
        return os.getenv("YOUTUBE_CLIENT_ID")
    if platform == "linkedin":
        return os.getenv("LINKEDIN_CLIENT_ID")
    if platform == "twitter":
        return os.getenv("TWITTER_API_KEY") or os.getenv("TWITTER_CLIENT_ID")
    if platform == "tiktok":
        return os.getenv("TIKTOK_CLIENT_KEY") or os.getenv("TIKTOK_CLIENT_ID")
    return None


def get_platform_account_id_label(platform: str) -> str:
    labels = {
        "instagram": "Instagram Account ID",
        "facebook": "Facebook Page ID",
        "youtube": "YouTube Channel ID",
        "linkedin": "LinkedIn Member ID",
        "twitter": "Twitter User ID",
        "tiktok": "TikTok Open ID",
    }
    return labels.get((platform or "").lower(), "Platform Account ID")


def get_platform_client(platform: str):
    """Get the appropriate client for a platform - creates client lazily"""
    platform = platform.lower()
    
    # Create client only when requested (lazy initialization)
    if platform == "youtube":
        return YouTubeClient()
    elif platform == "linkedin":
        return LinkedInClient()
    elif platform == "twitter":
        return TwitterClient()
    elif platform == "instagram":
        # Instagram → INSTAGRAM_APP_ID (falls back to META_APP_ID)
        return MetaClient(platform="instagram")
    elif platform == "facebook":
        # Facebook → FACEBOOK_APP_ID (falls back to META_APP_ID)
        return MetaClient(platform="facebook")
    elif platform == "tiktok":
        return TikTokClient()
    else:
        raise HTTPException(status_code=400, detail=f"Unsupported platform: {platform}")


@router.get("/app-config")
def list_platform_app_config():
    """
    Public (non-secret) OAuth App / Client IDs configured per platform.
    Use this so the UI can show which App ID each connect button will use.
    """
    providers = ["instagram", "facebook", "youtube", "linkedin", "twitter", "tiktok"]
    return {
        "platforms": [
            {
                "provider": provider,
                "app_id": get_platform_app_id(provider),
                "configured": bool(get_platform_app_id(provider)),
                "account_id_label": get_platform_account_id_label(provider),
            }
            for provider in providers
        ]
    }



@router.get("/")
def list_accounts(
    user_id: Optional[int] = Query(None, description="Filter by user ID"),
    current_user: Optional[User] = Depends(security.get_optional_current_user),
    db: Session = Depends(get_db),
    include_disconnected: bool = Query(False, description="Include disconnected accounts"),
    status: Optional[str] = Query(None, description="Filter status: connected, disconnected, all")
):
    """
    List social media accounts for current authenticated user's organization.
    Excludes removed/archived accounts (deleted_at IS NOT NULL) and returns active accounts.
    """
    query = db.query(SocialAccount).join(Platform).filter(SocialAccount.deleted_at.is_(None))
    
    if isinstance(current_user, User):
        if not current_user.is_superuser:
            membership = db.query(TeamMember).filter(
                TeamMember.user_id == current_user.id,
                TeamMember.status == "active"
            ).first()
            org_id = membership.organization_id if membership else None
            if org_id:
                query = query.filter(SocialAccount.organization_id == org_id)
            else:
                query = query.filter(SocialAccount.user_id == current_user.id)
    elif user_id:
        query = query.filter(SocialAccount.user_id == user_id)
        
    if status == "connected":
        query = query.filter(SocialAccount.is_connected == True, SocialAccount.is_active == True)
    elif status == "disconnected":
        query = query.filter(SocialAccount.is_connected == False)
    elif status == "all" or include_disconnected:
        pass  # Returns all non-deleted accounts for this tenant (both connected and disconnected)
    else:
        # Default: only active connected accounts
        query = query.filter(SocialAccount.is_connected == True, SocialAccount.is_active == True)
        
    accounts = query.all()
    
    return [
        {
            "id": account.id,
            "user_id": account.user_id,
            "platform_id": account.platform_id,
            "provider": account.platform.platform_type.value,
            "account_id": account.account_id,
            "account_id_label": get_platform_account_id_label(account.platform.platform_type.value),
            "app_id": get_platform_app_id(account.platform.platform_type.value),
            "username": account.username,
            "display_name": account.display_name,
            "avatar_url": account.avatar_url,
            "followers_count": account.followers_count,
            "is_connected": account.is_connected,
            "is_active": account.is_active,
            "deleted_at": account.deleted_at.isoformat() if account.deleted_at else None,
            "has_refresh_token": bool(account.refresh_token),
            "token_expires_at": account.token_expires_at.isoformat() if account.token_expires_at else None,
            "last_synced": account.last_synced.isoformat() if account.last_synced else None,
            "created_at": account.created_at.isoformat()
        }
        for account in accounts
    ]


from app.services import rbac_service
from app.services.rbac_service import Permission


def _enforce_account_tenant_and_permission(
    db: Session,
    current_user: User,
    account: SocialAccount,
    permission: Permission | str
):
    """
    Enforces tenant boundaries and permission capabilities for social accounts.
    Super Admin has platform authority across any tenant.
    Normal tenant roles must belong to account.organization_id.
    """
    if current_user.is_superuser or getattr(current_user, "role", "") == "super_admin":
        return

    membership = rbac_service.get_user_workspace_membership(db, current_user.id, account.organization_id)
    if not membership or membership.organization_id != account.organization_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Forbidden: Access denied to organization account {account.id}"
        )

    rbac_service.require_permission(db, current_user.id, account.organization_id, permission)


@router.post("/connect/initiate")
def initiate_oauth(
    provider: str = Query(..., description="Platform to connect (youtube, linkedin, twitter, instagram, facebook, tiktok)"),
    rerequest: bool = Query(True, description="Force Meta to re-ask declined permissions"),
    current_user: User = Depends(security.get_current_user),
    db: Session = Depends(get_db),
):
    """
    Initiate OAuth flow for a social media platform.
    Identity and tenant workspace are derived strictly from current_user JWT.
    """
    try:
        membership = rbac_service.get_user_workspace_membership(db, current_user.id)

        if current_user.is_superuser or (hasattr(current_user, "role") and str(current_user.role) == "super_admin"):
            org_id = membership.organization_id if membership else 1
        else:
            if not membership:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Workspace inactive or no active organization membership found for this user."
                )
            org_id = membership.organization_id
            rbac_service.require_permission(db, current_user.id, org_id, Permission.SOCIAL_ACCOUNTS_CONNECT)

        user_id = current_user.id
        logger.info(f"🔵 Initiating OAuth for provider={provider}, user_id={user_id}, org_id={org_id}, rerequest={rerequest}")
        
        client = get_platform_client(provider)
        
        raw_state = {
            "user_id": user_id,
            "organization_id": org_id,
            "provider": provider.lower(),
            "nonce": secrets.token_hex(16),
            "csrf_token": secrets.token_hex(16),
            "created_at": datetime.utcnow().isoformat()
        }

        # Get authorization URL. For PKCE flows we need the code_verifier from the client
        if provider.lower() in ["twitter", "tiktok"]:
            placeholder = "STATE_PLACEHOLDER"
            auth_url, code_verifier = client.get_authorization_url(state=placeholder)
            raw_state["code_verifier"] = code_verifier
            state = make_state_token(raw_state)
            from urllib.parse import urlparse, parse_qsl, urlencode, urlunparse
            parts = list(urlparse(auth_url))
            query = dict(parse_qsl(parts[4]))
            query["state"] = state
            parts[4] = urlencode(query)
            auth_url = urlunparse(parts)
        else:
            state = make_state_token(raw_state)
            if provider.lower() in ["facebook", "instagram"] and hasattr(client, "get_authorization_url"):
                auth_url = client.get_authorization_url(state=state, rerequest=rerequest)
            else:
                auth_url = client.get_authorization_url(state=state)
        
        logger.info(
            f"✅ OAuth initiated for {provider} by user {user_id} (org {org_id})",
            extra={
                "authorization_url": auth_url,
                "redirect_uri": client.redirect_uri,
                "state": state,
            }
        )
        
        return {
            "authorization_url": auth_url,
            "state": state,
            "redirect_uri": client.redirect_uri,
            "scopes": client.SCOPES,
            "provider": provider,
            "app_id": getattr(client, "app_id", None) or getattr(client, "client_id", None) or get_platform_app_id(provider),
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Failed to initiate OAuth for {provider}: {str(e)}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "provider": provider,
                "error": str(e)
            }
        )


@router.get("/connect/callback")
async def oauth_callback(
    request: Request,
    state: str = Query(..., description="State parameter for CSRF validation"),
    code: Optional[str] = Query(None, description="Authorization code"),
    error: Optional[str] = Query(None, description="OAuth error code"),
    error_description: Optional[str] = Query(None, description="OAuth error description"),
    db: Session = Depends(get_db)
):
    """
    OAuth callback endpoint - handles the redirect from social media platforms

    Args:
        request: FastAPI Request
        state: State parameter for CSRF validation (required)
        code: Optional authorization code (present on success)
        error: Optional OAuth error code (present on provider rejection)
        error_description: Optional human-readable error description from provider
        db: Database session
    """

    # Validate signed state token (stateless). Fallback to in-memory store if needed.
    try:
        state_data = load_state_token(state)
        user_id = state_data.get("user_id")
        organization_id = state_data.get("organization_id")
        provider = state_data.get("provider")
        code_verifier = state_data.get("code_verifier")
    except SignatureExpired:
        logger.warning("Expired OAuth state received: %s", state)
        return JSONResponse(
            status_code=400,
            content={"error": "Expired state parameter. Please start the OAuth flow again."}
        )
    except BadSignature:
        # Fallback: maybe old in-memory state was used
        if state in oauth_state_store:
            state_data = oauth_state_store.pop(state, None)
            user_id = state_data["user_id"]
            organization_id = state_data.get("organization_id")
            provider = state_data["provider"]
            code_verifier = state_data.get("code_verifier")
        else:
            logger.warning("Invalid or tampered OAuth state received: %s", state)
            return JSONResponse(
                status_code=400,
                content={"error": "Invalid state parameter. Please start the OAuth flow again."}
            )

    if not organization_id:
        membership = db.query(TeamMember).filter(
            TeamMember.user_id == user_id,
            TeamMember.status == "active"
        ).first()
        organization_id = membership.organization_id if membership else None

    if organization_id:
        org_exists = db.query(Organization).filter(Organization.id == organization_id).first()
        if not org_exists:
            organization_id = None

    # Handle explicit OAuth provider rejection (e.g. unauthorized_scope_error, access_denied)
    if error:
        logger.warning(
            "OAuth provider returned authorization error",
            extra={
                "provider": provider,
                "oauth_error": error,
            }
        )
        oauth_state_store.pop(state, None)
        provider_name_map = {
            "linkedin": "LinkedIn",
            "facebook": "Facebook",
            "instagram": "Instagram",
            "youtube": "YouTube",
            "twitter": "Twitter",
            "tiktok": "TikTok",
        }
        display_provider = provider_name_map.get(provider.lower(), provider.capitalize()) if provider else "OAuth"
        err_detail = f"{display_provider} authorization failed: {error_description or error}"
        return JSONResponse(
            status_code=400,
            content={
                "status": "error",
                "provider": provider,
                "error": error,
                "error_description": error_description,
                "detail": err_detail
            }
        )

    # Handle missing authorization code when no provider error exists
    if not code:
        logger.warning(
            "OAuth callback missing authorization code",
            extra={
                "provider": provider,
            }
        )
        oauth_state_store.pop(state, None)
        return JSONResponse(
            status_code=400,
            content={
                "status": "error",
                "provider": provider,
                "detail": "OAuth callback did not contain an authorization code."
            }
        )

    # Validate user exists before saving account data
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        logger.warning(f"User ID {user_id} not found. Creating a fallback user.")
        user = User(
            email=f"social_user_{state}@example.com",
            hashed_password="password",
            name="Social User",
            is_active=True,
            email_verified=True
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        user_id = user.id
    
    try:
        # Get the appropriate client
        client = get_platform_client(provider)
        
        # Exchange code for token
        if inspect.iscoroutinefunction(client.exchange_code_for_token):
            if provider in ["twitter", "tiktok"]:
                token_data = await client.exchange_code_for_token(code, code_verifier)
            else:
                token_data = await client.exchange_code_for_token(code)
        else:
            token_data = client.exchange_code_for_token(code)
        
        access_token = token_data.get("access_token")
        refresh_token = token_data.get("refresh_token")
        expires_in = token_data.get("expires_in")
        
        # Get or create platform
        platform_type_map = {
            "youtube": PlatformTypeEnum.YOUTUBE,
            "linkedin": PlatformTypeEnum.LINKEDIN,
            "twitter": PlatformTypeEnum.TWITTER,
            "instagram": PlatformTypeEnum.INSTAGRAM,
            "facebook": PlatformTypeEnum.FACEBOOK,
            "tiktok": PlatformTypeEnum.TIKTOK
        }
        
        platform = db.query(Platform).filter(
            Platform.platform_type == platform_type_map[provider]
        ).first()
        
        if not platform:
            raise HTTPException(status_code=404, detail=f"Platform {provider} not found in database")

        # 1. Multi-account flow for designated platforms
        if provider in ["youtube", "linkedin", "facebook", "instagram"]:
            destinations = []
            
            if provider == "youtube":
                channels = client.get_all_channels(access_token)
                if not channels:
                    raise HTTPException(status_code=400, detail="No YouTube channels found for this account.")
                destinations = [
                    {
                        "provider": "youtube",
                        "destination_type": "channel",
                        "external_id": str(ch["channel_id"]),
                        "id": str(ch["channel_id"]),
                        "name": ch["title"],
                        "username": ch.get("custom_url") or ch["title"],
                        "avatar_url": ch.get("thumbnail"),
                        "followers_count": ch.get("subscriber_count", 0),
                        "parent_id": None,
                        "type": "channel",
                        "extra_data": ch
                    }
                    for ch in channels
                ]
                
            elif provider == "linkedin":
                personal_info = await client.get_user_info(access_token)
                user_id_str = str(personal_info["user_id"])
                dest_name = personal_info.get("full_name") or "LinkedIn Member"
                dest_username = (
                    personal_info.get("username")
                    or personal_info.get("email")
                    or dest_name
                    or user_id_str
                )
                dest_avatar = personal_info.get("avatar_url") or personal_info.get("profile_url")
                destinations = [
                    {
                        "provider": "linkedin",
                        "destination_type": "person",
                        "external_id": user_id_str,
                        "id": user_id_str,
                        "name": dest_name,
                        "username": dest_username,
                        "avatar_url": dest_avatar,
                        "followers_count": 0,
                        "parent_id": None,
                        "type": "person",
                        "extra_data": personal_info
                    }
                ]
                # Safely try fetching company pages managed by user
                try:
                    orgs = await client.get_organizations(access_token)
                    for org in orgs:
                        destinations.append({
                            "provider": "linkedin",
                            "destination_type": "organization",
                            "external_id": str(org["urn"]),
                            "id": str(org["urn"]),
                            "name": org["name"],
                            "username": org["name"],
                            "avatar_url": None,
                            "followers_count": 0,
                            "parent_id": None,
                            "type": "organization",
                            "extra_data": org
                        })
                except Exception as org_exc:
                    logger.warning(f"LinkedIn organization discovery skipped/permission error: {org_exc}")
                    
            elif provider == "facebook":
                pages = await client.get_user_pages(access_token)
                if not pages:
                    raise HTTPException(status_code=400, detail="No Facebook pages found.")
                for page in pages:
                    picture_url = page.get("picture", {}).get("data", {}).get("url") if isinstance(page.get("picture"), dict) else None
                    followers = page.get("followers_count") or page.get("fan_count") or 0
                    destinations.append({
                        "provider": "facebook",
                        "destination_type": "page",
                        "external_id": str(page["id"]),
                        "id": str(page["id"]),
                        "name": page["name"],
                        "username": page["name"],
                        "avatar_url": picture_url,
                        "followers_count": followers,
                        "parent_id": None,
                        "type": "page",
                        "extra_data": page
                    })
                
            elif provider == "instagram":
                ig_accounts = await client.get_all_instagram_accounts(access_token)
                if not ig_accounts:
                    raise HTTPException(status_code=400, detail="No Instagram Business Accounts found connected to your Facebook Pages.")
                for ig in ig_accounts:
                    destinations.append({
                        "provider": "instagram",
                        "destination_type": "professional_account",
                        "external_id": str(ig["account_id"]),
                        "id": str(ig["account_id"]),
                        "name": ig.get("name") or ig.get("username"),
                        "username": ig.get("username"),
                        "avatar_url": ig.get("profile_picture"),
                        "followers_count": ig.get("followers_count", 0),
                        "parent_id": str(ig.get("facebook_page_id") or ""),
                        "type": "professional_account",
                        "extra_data": ig
                    })

            # Store in oauth_temp_store
            temp_id = secrets.token_urlsafe(16)
            oauth_temp_store[temp_id] = {
                "user_id": user_id,
                "organization_id": organization_id,
                "provider": provider,
                "platform_id": platform.id,
                "access_token": access_token,
                "refresh_token": refresh_token,
                "expires_in": expires_in,
                "destinations": destinations,
                "created_at": datetime.utcnow()
            }
            
            # Remove raw oauth state since we are moving to selector screen
            oauth_state_store.pop(state, None)
            
            # Generate the selector HTML page
            dest_items_html = ""
            for dest in destinations:
                name = dest["name"]
                initial = name[0].upper() if name else "?"
                type_label = dest["type"].upper()
                dest_id = dest["id"]
                avatar_html = f'<img src="{dest["avatar_url"]}" class="avatar" alt="{name}">' if dest.get("avatar_url") else f'<div class="placeholder-avatar">{initial}</div>'
                
                dest_items_html += f"""
                <label class="destination-item" onclick="toggleItem(this)">
                    <input type="checkbox" name="selected_ids" value="{dest_id}" onchange="updateButtonState()">
                    {avatar_html}
                    <div class="info">
                        <h3 class="name">{name}</h3>
                        <p class="type-badge">{type_label}</p>
                    </div>
                    <div class="checkbox-container">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round">
                            <polyline points="20 6 9 17 4 12"></polyline>
                        </svg>
                    </div>
                </label>
                """
            
            provider_display = provider.capitalize()
            rendered_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Connect {provider_display} - PostPilot</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
    <style>
        body {{
            font-family: 'Inter', sans-serif;
            background-color: #F8F8F6;
            color: #1F2937;
            margin: 0;
            padding: 2rem 1.5rem;
            display: flex;
            justify-content: center;
            align-items: center;
            min-height: 100vh;
            box-sizing: border-box;
        }}
        .container {{
            background-color: #ffffff;
            border-radius: 1.25rem;
            box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.05), 0 8px 10px -6px rgba(0, 0, 0, 0.05);
            width: 100%;
            max-width: 480px;
            padding: 2.5rem;
            text-align: left;
        }}
        .header {{
            margin-bottom: 2rem;
        }}
        .title {{
            font-size: 1.5rem;
            font-weight: 700;
            color: #111827;
            margin: 0 0 0.5rem 0;
        }}
        .subtitle {{
            font-size: 0.875rem;
            color: #6B7280;
            margin: 0;
            line-height: 1.25rem;
        }}
        .form-group {{
            margin-bottom: 2rem;
        }}
        .destination-list {{
            display: flex;
            flex-direction: column;
            gap: 0.75rem;
            max-height: 280px;
            overflow-y: auto;
            padding-right: 0.5rem;
            margin-bottom: 1.5rem;
        }}
        .destination-item {{
            display: flex;
            align-items: center;
            padding: 1rem;
            border: 2px solid #E7E5E4;
            border-radius: 0.875rem;
            cursor: pointer;
            transition: all 0.2s ease;
            position: relative;
        }}
        .destination-item:hover {{
            border-color: #0F766E;
            background-color: #F0FDFA;
        }}
        .destination-item.selected {{
            border-color: #0F766E;
            background-color: #ECFDF5;
        }}
        .avatar {{
            width: 2.5rem;
            height: 2.5rem;
            border-radius: 50%;
            background-color: #F3F4F6;
            margin-right: 1rem;
            object-fit: cover;
            flex-shrink: 0;
        }}
        .placeholder-avatar {{
            width: 2.5rem;
            height: 2.5rem;
            border-radius: 50%;
            background-color: #E6F4F1;
            color: #0F766E;
            font-weight: 700;
            display: flex;
            align-items: center;
            justify-content: center;
            margin-right: 1rem;
            font-size: 1.125rem;
            flex-shrink: 0;
        }}
        .info {{
            flex-grow: 1;
            min-width: 0;
        }}
        .name {{
            font-size: 0.9375rem;
            font-weight: 600;
            color: #111827;
            margin: 0 0 0.25rem 0;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }}
        .type-badge {{
            font-size: 0.75rem;
            font-weight: 500;
            color: #6B7280;
            margin: 0;
        }}
        .checkbox-container {{
            display: flex;
            align-items: center;
            justify-content: center;
            width: 1.375rem;
            height: 1.375rem;
            border: 2px solid #D1D5DB;
            border-radius: 0.375rem;
            transition: all 0.2s ease;
            flex-shrink: 0;
        }}
        .destination-item input[type="checkbox"] {{
            position: absolute;
            opacity: 0;
            cursor: pointer;
            height: 0;
            width: 0;
        }}
        .destination-item input[type="checkbox"]:checked ~ .checkbox-container {{
            background-color: #0F766E;
            border-color: #0F766E;
        }}
        .checkbox-container svg {{
            display: none;
            width: 0.875rem;
            height: 0.875rem;
            color: white;
        }}
        .destination-item input[type="checkbox"]:checked ~ .checkbox-container svg {{
            display: block;
        }}
        .submit-btn {{
            background-color: #0F766E;
            color: #ffffff;
            font-weight: 600;
            font-size: 0.9375rem;
            border: none;
            border-radius: 0.75rem;
            padding: 0.875rem;
            width: 100%;
            cursor: pointer;
            transition: background-color 0.2s ease;
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 0.5rem;
        }}
        .submit-btn:hover {{
            background-color: #115E59;
        }}
        .submit-btn:disabled {{
            background-color: #9CA3AF;
            cursor: not-allowed;
        }}
        .destination-list::-webkit-scrollbar {{
            width: 6px;
        }}
        .destination-list::-webkit-scrollbar-track {{
            background: #F1F1F1;
            border-radius: 10px;
        }}
        .destination-list::-webkit-scrollbar-thumb {{
            background: #D1D5DB;
            border-radius: 10px;
        }}
        .destination-list::-webkit-scrollbar-thumb:hover {{
            background: #9CA3AF;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1 class="title">Connect {provider_display}</h1>
            <p class="subtitle">Select the pages, channels, or profiles you want to connect to your PostPilot account.</p>
        </div>
        <form action="/api/v1/social-accounts/connect/save-selected" method="POST">
            <input type="hidden" name="temp_id" value="{temp_id}">
            <div class="form-group">
                <div class="destination-list">
                    {dest_items_html}
                </div>
            </div>
            <button type="submit" id="submit-btn" class="submit-btn" disabled>
                Connect Selected
            </button>
        </form>
    </div>
    <script>
        function toggleItem(label) {{
            const checkbox = label.querySelector('input[type="checkbox"]');
            setTimeout(() => {{
                if (checkbox.checked) {{
                    label.classList.add('selected');
                }} else {{
                    label.classList.remove('selected');
                }}
                updateButtonState();
            }}, 10);
        }}
        function updateButtonState() {{
            const checkboxes = document.querySelectorAll('input[name="selected_ids"]:checked');
            const submitBtn = document.getElementById('submit-btn');
            submitBtn.disabled = checkboxes.length === 0;
        }}
        window.addEventListener('load', () => {{
            updateButtonState();
        }});
    </script>
</body>
</html>"""
            return HTMLResponse(content=rendered_html)
            
        # 2. Existing single-account flows (Twitter, TikTok, etc.)
        else:
            if provider == "twitter":
                account_info = await client.get_user_info(access_token)
                account_id = account_info["user_id"]
                username = account_info["username"]
                display_name = account_info["name"]
                avatar_url = account_info.get("profile_image")
                followers_count = account_info.get("followers_count", 0)
                
            elif provider == "tiktok":
                open_id = token_data.get("open_id")
                account_info = await client.get_user_info(access_token, open_id)
                account_id = account_info["open_id"]
                username = account_info["username"]
                display_name = account_info["username"]
                avatar_url = account_info.get("avatar_url")
                followers_count = account_info.get("follower_count", 0)
                
            # Check if account already exists
            existing_account = db.query(SocialAccount).filter(
                SocialAccount.platform_id == platform.id,
                SocialAccount.account_id == account_id
            ).first()
            
            token_expires_at = None
            if expires_in:
                token_expires_at = datetime.utcnow() + timedelta(seconds=expires_in)
            
            if existing_account:
                # Update existing account
                existing_account.user_id = user_id
                existing_account.organization_id = organization_id
                existing_account.access_token = access_token
                existing_account.refresh_token = refresh_token
                existing_account.token_expires_at = token_expires_at
                existing_account.is_connected = True
                existing_account.last_synced = datetime.utcnow()
                existing_account.username = username
                existing_account.display_name = display_name
                existing_account.avatar_url = avatar_url
                existing_account.followers_count = followers_count
                
                db.commit()
                db.refresh(existing_account)
                logger.info(f"Updated existing {provider} account for user {user_id} (org {organization_id})")
            else:
                # Create new account
                new_account = SocialAccount(
                    user_id=user_id,
                    organization_id=organization_id,
                    platform_id=platform.id,
                    account_id=account_id,
                    username=username,
                    display_name=display_name,
                    avatar_url=avatar_url,
                    followers_count=followers_count,
                    access_token=access_token,
                    refresh_token=refresh_token,
                    token_expires_at=token_expires_at,
                    is_active=True,
                    is_connected=True,
                    last_synced=datetime.utcnow(),
                    account_metadata=account_info
                )
                
                db.add(new_account)
                db.commit()
                db.refresh(new_account)
                logger.info(f"Created new {provider} account for user {user_id}")
            
            oauth_state_store.pop(state, None)
            
            # Redirect directly to success page
            frontend_origin = "http://localhost:5173"
            referer = request.headers.get("referer") or ""
            if "localhost:5173" in referer or "127.0.0.1:5173" in referer:
                frontend_origin = "http://localhost:5173"
            elif "localhost:3000" in referer or "127.0.0.1:3000" in referer:
                frontend_origin = "http://localhost:3000"
            
            allowed = os.getenv("ALLOWED_ORIGINS", "")
            if allowed:
                origins = [o.strip() for o in allowed.split(",")]
                for o in origins:
                    if "8000" not in o:
                        frontend_origin = o
                        break
            
            return RedirectResponse(url=f"{frontend_origin}/oauth-success?provider={provider}&username={username}")
    
        
    except HTTPException:
        # Preserve intentional FastAPI HTTP exceptions (e.g. 400 No Facebook pages found, 404 Platform not found)
        oauth_state_store.pop(state, None)
        raise
    except httpx.HTTPError as e:
        logger.warning(
            "OAuth provider API HTTP request failed",
            extra={
                "provider": provider,
                "error_type": type(e).__name__,
            }
        )
        oauth_state_store.pop(state, None)
        display_provider = provider.capitalize() if provider else "OAuth"
        return JSONResponse(
            status_code=400,
            content={
                "status": "error",
                "provider": provider,
                "error": "oauth_provider_error",
                "detail": f"{display_provider} authorization could not be completed."
            }
        )
    except Exception as e:
        logger.exception(
            "Unexpected OAuth callback failure",
            extra={
                "provider": provider,
                "user_id": user_id,
                "organization_id": organization_id,
            }
        )
        oauth_state_store.pop(state, None)
        display_provider = provider.capitalize() if provider else "OAuth"
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "provider": provider,
                "error": "oauth_callback_failed",
                "detail": f"Unable to complete {display_provider} account connection."
            }
        )


@router.get("/connect/destinations/{temp_id}", response_model=DestinationsResponse)
def get_destinations_for_temp_session(temp_id: str):
    """
    Get normalized available destinations for an active OAuth transaction (JSON endpoint for SPA/mobile).
    """
    session = oauth_temp_store.get(temp_id)
    if not session:
        raise HTTPException(status_code=400, detail="Invalid or expired selection session.")
    
    normalized_list = []
    for d in session.get("destinations", []):
        normalized_list.append(
            NormalizedDestination(
                provider=session["provider"],
                destination_type=d.get("destination_type", d.get("type", "account")),
                external_id=str(d.get("external_id") or d.get("id")),
                name=d["name"],
                username=d.get("username"),
                avatar_url=d.get("avatar_url"),
                followers_count=d.get("followers_count", 0),
                parent_id=d.get("parent_id"),
                metadata=d.get("extra_data", {})
            )
        )
    
    return DestinationsResponse(
        temp_id=temp_id,
        provider=session["provider"],
        destinations=normalized_list
    )


def _persist_selected_destinations(
    db: Session,
    temp_id: str,
    selected_ids: list[str]
) -> tuple[dict[str, Any], list[SocialAccount]]:
    """
    Private helper to validate, upsert, and commit selected OAuth destinations atomically.
    Does NOT pop temp_id if validation or database persistence fails.
    """
    session = oauth_temp_store.get(temp_id)
    if not session:
        raise HTTPException(status_code=400, detail="Invalid or expired selection session.")

    user_id = session["user_id"]
    organization_id = session.get("organization_id")
    if not organization_id:
        membership = db.query(TeamMember).filter(
            TeamMember.user_id == user_id,
            TeamMember.status == "active"
        ).first()
        organization_id = membership.organization_id if membership else None

    if organization_id:
        org_exists = db.query(Organization).filter(Organization.id == organization_id).first()
        if not org_exists:
            organization_id = None

    provider = session["provider"]
    platform_id = session["platform_id"]
    expires_in = session.get("expires_in")

    allowed_dest_map = {
        str(d.get("external_id") or d.get("id")): d
        for d in session.get("destinations", [])
    }
    selected_destinations = [
        allowed_dest_map[sid] for sid in selected_ids if sid in allowed_dest_map
    ]

    if not selected_destinations:
        raise HTTPException(status_code=400, detail="No valid destinations selected for this OAuth session.")

    token_expires_at = None
    if expires_in:
        token_expires_at = datetime.utcnow() + timedelta(seconds=expires_in)

    saved_accounts = []

    try:
        for dest in selected_destinations:
            dest_id = str(dest.get("external_id") or dest.get("id"))
            
            # Username & Name fallbacks to ensure SocialAccount.username (nullable=False) is never None
            dest_username = (
                dest.get("username")
                or dest.get("name")
                or str(dest.get("external_id"))
            )
            dest_name = dest.get("name") or dest_username
            dest_avatar_url = dest.get("avatar_url")
            dest_followers_count = dest.get("followers_count", 0)
            extra = dest.get("extra_data", {})

            access_token_to_save = session["access_token"]
            refresh_token_to_save = session.get("refresh_token")

            if provider == "facebook" and "access_token" in extra:
                access_token_to_save = extra["access_token"]
                refresh_token_to_save = None
            elif provider == "instagram" and "page_access_token" in extra:
                access_token_to_save = extra["page_access_token"]
                refresh_token_to_save = None

            existing_account = db.query(SocialAccount).filter(
                SocialAccount.platform_id == platform_id,
                SocialAccount.account_id == dest_id
            ).first()

            if existing_account:
                existing_account.user_id = user_id
                existing_account.organization_id = organization_id
                existing_account.access_token = access_token_to_save
                existing_account.refresh_token = refresh_token_to_save
                existing_account.token_expires_at = token_expires_at
                existing_account.is_connected = True
                existing_account.is_active = True
                existing_account.deleted_at = None  # Restore if previously soft-deleted/removed
                existing_account.last_synced = datetime.utcnow()
                existing_account.username = dest_username
                existing_account.display_name = dest_name
                existing_account.avatar_url = dest_avatar_url
                existing_account.followers_count = dest_followers_count
                existing_account.account_metadata = extra
                saved_accounts.append(existing_account)
                logger.info(f"Updated existing {provider} account: {dest_username} for user {user_id} (org {organization_id})")
            else:
                new_account = SocialAccount(
                    user_id=user_id,
                    organization_id=organization_id,
                    platform_id=platform_id,
                    account_id=dest_id,
                    username=dest_username,
                    display_name=dest_name,
                    avatar_url=dest_avatar_url,
                    followers_count=dest_followers_count,
                    access_token=access_token_to_save,
                    refresh_token=refresh_token_to_save,
                    token_expires_at=token_expires_at,
                    is_active=True,
                    is_connected=True,
                    last_synced=datetime.utcnow(),
                    account_metadata=extra
                )
                db.add(new_account)
                saved_accounts.append(new_account)
                logger.info(f"Created new {provider} account: {dest_username} for user {user_id}")

        db.flush()
        db.commit()
        for acc in saved_accounts:
            db.refresh(acc)

        # Invalidate OAuth temp transaction ONLY after successful DB commit
        oauth_temp_store.pop(temp_id, None)
        return session, saved_accounts

    except HTTPException:
        db.rollback()
        raise
    except Exception as exc:
        db.rollback()
        logger.exception(
            "OAuth selected-account persistence failed",
            extra={
                "temp_id": temp_id,
                "provider": provider,
                "user_id": user_id,
            }
        )
        raise HTTPException(
            status_code=500,
            detail="Failed to save selected social accounts"
        )


@router.post("/connect/destinations/save")
async def save_selected_json(
    payload: SaveSelectedAccountsRequest,
    db: Session = Depends(get_db)
):
    """
    Save selected social accounts via JSON payload (REST endpoint for SPA/mobile).
    Enforces strict security validation: selected IDs must exist within the temp_id transaction.
    """
    session, saved_accounts = _persist_selected_destinations(db, payload.temp_id, payload.selected_ids)
    provider = session["provider"]
    
    return {
        "status": "success",
        "saved_count": len(saved_accounts),
        "provider": provider,
        "accounts": [
            {
                "id": acc.id,
                "account_id": acc.account_id,
                "username": acc.username,
                "display_name": acc.display_name,
            }
            for acc in saved_accounts
        ]
    }


@router.post("/connect/save-selected")
async def save_selected(
    request: Request,
    temp_id: str = Form(...),
    selected_ids: list[str] = Form(default=[]),
    db: Session = Depends(get_db)
):
    """
    Save selected social accounts / pages / channels after user selection (HTML Form endpoint).
    """
    session, saved_accounts = _persist_selected_destinations(db, temp_id, selected_ids)
    provider = session["provider"]
    first_username = saved_accounts[0].username if saved_accounts else "Social Account"

    frontend_origin = "http://localhost:5173"
    referer = request.headers.get("referer") or ""
    if "localhost:5173" in referer or "127.0.0.1:5173" in referer:
        frontend_origin = "http://localhost:5173"
    elif "localhost:3000" in referer or "127.0.0.1:3000" in referer:
        frontend_origin = "http://localhost:3000"

    allowed = os.getenv("ALLOWED_ORIGINS", "")
    if allowed:
        origins = [o.strip() for o in allowed.split(",")]
        for o in origins:
            if "8000" not in o:
                frontend_origin = o
                break

    redirect_url = f"{frontend_origin}/oauth-success?provider={provider}&username={first_username}"
    logger.info(f"Redirecting popup to: {redirect_url}")
    return RedirectResponse(url=redirect_url, status_code=303)



@router.post("/connect")
async def connect_account(
    provider: str = Query(..., description="Platform to connect"),
    current_user: User = Depends(security.get_current_user),
    db: Session = Depends(get_db)
):
    """
    Simplified connect endpoint - initiates OAuth flow
    """
    return initiate_oauth(provider=provider, current_user=current_user, db=db)


@router.post("/{account_id}/reconnect")
async def reconnect_account(
    account_id: int,
    current_user: User = Depends(security.get_current_user),
    db: Session = Depends(get_db)
):
    """
    Mark a disconnected account as reconnected and ready to use
    """
    account = db.query(SocialAccount).filter(SocialAccount.id == account_id).first()
    
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")

    _enforce_account_tenant_and_permission(db, current_user, account, Permission.SOCIAL_ACCOUNTS_CONNECT)
    
    account.is_connected = True
    account.is_active = True
    account.deleted_at = None
    db.commit()
    
    logger.info(f"Reconnected social account {account_id}")
    
    return {
        "status": "connected",
        "account_id": account_id,
        "provider": account.platform.platform_type.value,
        "message": f"Account {account.username} is now connected"
    }


@router.post("/{account_id}/disconnect")
def disconnect_account_post(
    account_id: int,
    current_user: User = Depends(security.get_current_user),
    db: Session = Depends(get_db)
):
    """
    Disconnect a social media account (sets is_connected=False, keeps deleted_at=NULL)
    """
    account = db.query(SocialAccount).filter(SocialAccount.id == account_id).first()
    
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")

    _enforce_account_tenant_and_permission(db, current_user, account, Permission.SOCIAL_ACCOUNTS_DISCONNECT)
    
    account.is_connected = False
    account.is_active = False
    account.deleted_at = None
    db.commit()
    
    logger.info(f"Disconnected social account {account_id}")
    
    return {
        "status": "disconnected",
        "account_id": account_id,
        "provider": account.platform.platform_type.value
    }


@router.delete("/{account_id}")
def remove_account(
    account_id: int,
    current_user: User = Depends(security.get_current_user),
    db: Session = Depends(get_db)
):
    """
    Soft-delete / archive a social media account (sets deleted_at=utcnow, is_connected=False, is_active=False).
    Performs SOFT DELETE to preserve historical references.
    """
    account = db.query(SocialAccount).filter(SocialAccount.id == account_id).first()
    
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")

    _enforce_account_tenant_and_permission(db, current_user, account, Permission.SOCIAL_ACCOUNTS_REMOVE)
    
    account.deleted_at = datetime.utcnow()
    account.is_connected = False
    account.is_active = False
    db.commit()
    
    logger.info(f"Soft-deleted (archived) social account {account_id}")
    
    return {
        "status": "removed",
        "account_id": account_id,
        "provider": account.platform.platform_type.value,
        "message": f"Account {account.username} has been archived/removed"
    }


@router.post("/{account_id}/sync")
async def sync_account(
    account_id: int,
    current_user: User = Depends(security.get_current_user),
    db: Session = Depends(get_db)
):
    """
    Sync account information from platform
    
    Args:
        account_id: Social account ID
        
    Returns:
        Updated account information
    """
    account = db.query(SocialAccount).filter(SocialAccount.id == account_id).first()
    
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")

    _enforce_account_tenant_and_permission(db, current_user, account, Permission.SOCIAL_ACCOUNTS_MANAGE)
    
    if not account.is_connected:
        raise HTTPException(status_code=400, detail="Account is not connected")
    
    try:
        provider = account.platform.platform_type.value
        client = get_platform_client(provider)
        
        # Refresh token if needed
        if account.token_expires_at and account.token_expires_at < datetime.utcnow():
            if account.refresh_token:
                logger.info(f"Refreshing token for {provider} account {account_id}")
                if provider in ["youtube", "twitter", "tiktok"]:
                    token_data = await client.refresh_access_token(account.refresh_token)
                    account.access_token = token_data["access_token"]
                    if token_data.get("refresh_token"):
                        account.refresh_token = token_data["refresh_token"]
                    if token_data.get("expires_in"):
                        account.token_expires_at = datetime.utcnow() + timedelta(seconds=token_data["expires_in"])
        
        # Get updated info from platform
        account.last_synced = datetime.utcnow()
        db.commit()
        
        logger.info(f"Synced {provider} account {account_id}")
        
        return {
            "status": "synced",
            "account_id": account_id,
            "provider": provider,
            "last_synced": account.last_synced.isoformat()
        }
        
    except Exception as e:
        logger.error(f"Failed to sync account {account_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))
