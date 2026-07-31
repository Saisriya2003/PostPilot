"""
Social accounts API endpoints for OAuth connection and management
"""
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import RedirectResponse, JSONResponse, HTMLResponse
from sqlalchemy.orm import Session
from typing import Optional, Dict, Any
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
import logging
import os
import secrets
import inspect
import html
import json
from datetime import datetime, timedelta

from app.database.connection import get_db
from app.models.base import SocialAccount, Platform, User, PlatformTypeEnum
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


def _oauth_result_page(
    *,
    success: bool,
    provider: str,
    username: str,
    message: str,
    status_code: int = 200,
) -> HTMLResponse:
    """Popup-friendly result page that notifies the opener and closes."""
    payload = {
        "type": "oauth-success" if success else "oauth-error",
        "provider": provider,
        "username": username,
        "error": None if success else message,
        "message": message,
    }
    title = "Connected" if success else "Connection failed"
    color = "#0F766E" if success else "#B91C1C"
    safe_message = html.escape(message or "")
    safe_provider = html.escape(provider or "")
    safe_username = html.escape(username or "")
    payload_json = json.dumps(payload)
    body = f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8" />
  <title>{title}</title>
  <style>
    body {{ font-family: system-ui, sans-serif; background:#F8F8F6; display:flex; align-items:center; justify-content:center; min-height:100vh; margin:0; }}
    .card {{ background:white; border-radius:16px; padding:28px; width:min(420px, 92vw); text-align:center; box-shadow:0 8px 30px rgba(0,0,0,.08); }}
    h1 {{ margin:0 0 8px; color:#111827; font-size:22px; }}
    p {{ color:#6B7280; margin:0 0 8px; line-height:1.45; }}
    .ok {{ color:{color}; font-weight:600; }}
  </style>
</head>
<body>
  <div class="card">
    <h1 class="ok">{title}</h1>
    <p><strong>{safe_provider}</strong>{f' · {safe_username}' if username else ''}</p>
    <p>{safe_message}</p>
    <p style="font-size:13px;color:#9CA3AF">This window will close automatically…</p>
  </div>
  <script>
    (function () {{
      var payload = {payload_json};
      try {{
        if (window.opener && !window.opener.closed) {{
          window.opener.postMessage(payload, "*");
        }}
      }} catch (e) {{}}
      setTimeout(function () {{ window.close(); }}, 1600);
    }})();
  </script>
</body>
</html>"""
    return HTMLResponse(content=body, status_code=status_code)


def load_state_token(token: str) -> Dict[str, Any]:
    return _state_serializer.loads(token, max_age=_STATE_MAX_AGE)


def cleanup_expired_states():
    """Remove states older than 30 minutes"""
    from datetime import datetime, timedelta
    cutoff_time = datetime.utcnow() - timedelta(minutes=30)
    
    expired_states = [
        state for state, data in oauth_state_store.items()
        if data.get("created_at", datetime.min) < cutoff_time
    ]
    
    for state in expired_states:
        oauth_state_store.pop(state, None)
    
    if expired_states:
        logger.info(f"Cleaned up {len(expired_states)} expired OAuth states")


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
    db: Session = Depends(get_db),
    user_id: Optional[int] = Query(None, description="Filter by user ID")
):
    """
    List all connected social media accounts
    
    Args:
        user_id: Optional user ID to filter accounts
        
    Returns:
        List of connected social media accounts
    """
    query = db.query(SocialAccount).join(Platform)
    
    if user_id:
        query = query.filter(SocialAccount.user_id == user_id)
    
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
            "has_refresh_token": bool(account.refresh_token),
            "token_expires_at": account.token_expires_at.isoformat() if account.token_expires_at else None,
            "last_synced": account.last_synced.isoformat() if account.last_synced else None,
            "created_at": account.created_at.isoformat()
        }
        for account in accounts
    ]


@router.post("/connect/initiate")
def initiate_oauth(
    provider: str = Query(..., description="Platform to connect (youtube, linkedin, twitter, instagram, facebook, tiktok)"),
    user_id: int = Query(..., description="User ID initiating connection"),
    rerequest: bool = Query(True, description="Force Meta to re-ask declined permissions"),
):
    """
    Initiate OAuth flow for a social media platform

    Args:
        provider: Platform name
        user_id: User ID
        rerequest: For Meta platforms, re-ask previously declined permissions

    Returns:
        Authorization URL to redirect user to
    """
    try:
        logger.info(f"🔵 Initiating OAuth for provider={provider}, user_id={user_id}, rerequest={rerequest}")
        
        client = get_platform_client(provider)
        
        # Generate state for CSRF protection. Use signed token so state is stateless
        raw_state = {
            "user_id": user_id,
            "provider": provider.lower(),
            "created_at": datetime.utcnow().isoformat()
        }

        # Get authorization URL. For PKCE flows we need the code_verifier from the client
        if provider.lower() in ["twitter", "tiktok"]:
            # Request an auth URL with a placeholder state so client returns code_verifier
            placeholder = "STATE_PLACEHOLDER"
            auth_url, code_verifier = client.get_authorization_url(state=placeholder)
            raw_state["code_verifier"] = code_verifier
            # Create signed state token and replace placeholder in the returned URL
            state = make_state_token(raw_state)
            from urllib.parse import urlparse, parse_qsl, urlencode, urlunparse
            parts = list(urlparse(auth_url))
            query = dict(parse_qsl(parts[4]))
            query["state"] = state
            parts[4] = urlencode(query)
            auth_url = urlunparse(parts)
        else:
            # Create signed state token and pass into client's URL generator
            state = make_state_token(raw_state)
            if provider.lower() in ["facebook", "instagram"] and hasattr(client, "get_authorization_url"):
                auth_url = client.get_authorization_url(state=state, rerequest=rerequest)
            else:
                auth_url = client.get_authorization_url(state=state)
        
        logger.info(
            f"✅ OAuth initiated for {provider} by user {user_id}",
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
    code: str = Query(..., description="Authorization code"),
    state: str = Query(..., description="State parameter"),
    db: Session = Depends(get_db)
):
    """
    OAuth callback endpoint - handles the redirect from social media platforms

    Args:
        code: Authorization code
        state: State parameter for CSRF validation
        db: Database session

    Returns:
        Success message with account details
    """

    # Validate signed state token (stateless). Fallback to in-memory store if needed.
    try:
        state_data = load_state_token(state)
        user_id = state_data.get("user_id")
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
            provider = state_data["provider"]
            code_verifier = state_data.get("code_verifier")
        else:
            logger.warning("Invalid or tampered OAuth state received: %s", state)
            return JSONResponse(
                status_code=400,
                content={"error": "Invalid state parameter. Please start the OAuth flow again."}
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
        
        # Get user/account info from platform
        account_info = None
        
        if provider == "youtube":
            account_info = client.get_channel_info(access_token)
            account_id = account_info["channel_id"]
            username = account_info["title"]
            display_name = account_info["title"]
            avatar_url = account_info.get("thumbnail")
            followers_count = account_info.get("subscriber_count", 0)
            
        elif provider == "linkedin":
            account_info = await client.get_user_info(access_token)
            account_id = account_info["user_id"]
            username = account_info["email"]
            display_name = account_info["full_name"]
            avatar_url = None
            followers_count = 0
            
        elif provider == "twitter":
            account_info = await client.get_user_info(access_token)
            account_id = account_info["user_id"]
            username = account_info["username"]
            display_name = account_info["name"]
            avatar_url = account_info.get("profile_image")
            followers_count = account_info.get("followers_count", 0)
            
        elif provider in ["instagram", "facebook"]:
            # For Meta platforms, get pages first
            pages = await client.get_user_pages(access_token)
            if not pages:
                raise HTTPException(
                    status_code=400,
                    detail=(
                        "No Facebook Pages were returned for the Facebook account you signed in with. "
                        "Instagram/Facebook reconnect requires a Facebook Page you manage, with an "
                        "Instagram Business/Creator account linked to that Page. "
                        "In the Facebook permission popup, grant access to your Page(s). "
                        "If your Meta app is in Development mode, add this Facebook user as an Admin/Tester."
                    ),
                )
            
            # Prefer a page that already has Instagram linked when connecting Instagram
            page = pages[0]
            page_access_token = page['access_token']
            
            if provider == "instagram":
                account_info = None
                last_ig_err = None
                for candidate in pages:
                    try:
                        account_info = await client.get_instagram_account(
                            candidate["id"], candidate["access_token"]
                        )
                        page = candidate
                        page_access_token = candidate["access_token"]
                        break
                    except Exception as ig_err:
                        last_ig_err = ig_err
                        continue
                if account_info is None:
                    page_names = ", ".join(
                        p.get("name") or p.get("id") or "?" for p in pages[:5]
                    )
                    raise HTTPException(
                        status_code=400,
                        detail=(
                            "None of your Facebook Pages have a linked Instagram Business/Creator account "
                            f"(checked: {page_names}). Link Instagram in Meta Business Suite, then reconnect. "
                            f"({last_ig_err})"
                        ),
                    )
                account_id = account_info["account_id"]
                username = account_info["username"]
                display_name = account_info.get("name", username)
                avatar_url = account_info.get("profile_picture")
                followers_count = account_info.get("followers_count", 0)
                # Store page access token instead
                access_token = page_access_token
            else:  # facebook
                account_id = page['id']
                username = page['name']
                display_name = page['name']
                avatar_url = None
                followers_count = 0
                access_token = page_access_token
            
        elif provider == "tiktok":
            open_id = token_data.get("open_id")
            account_info = await client.get_user_info(access_token, open_id)
            account_id = account_info["open_id"]
            username = account_info["username"]
            display_name = account_info["username"]
            avatar_url = account_info.get("avatar_url")
            followers_count = account_info.get("follower_count", 0)
        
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
        
        # Check if account already exists
        existing_account = db.query(SocialAccount).filter(
            SocialAccount.platform_id == platform.id,
            SocialAccount.account_id == account_id
        ).first()
        
        token_expires_at = None
        if expires_in:
            token_expires_at = datetime.utcnow() + timedelta(seconds=expires_in)
        
        if existing_account:
            # Re-bind account to the user who just completed OAuth
            existing_account.user_id = user_id
            existing_account.access_token = access_token
            existing_account.refresh_token = refresh_token
            existing_account.token_expires_at = token_expires_at
            existing_account.is_connected = True
            existing_account.is_active = True
            existing_account.last_synced = datetime.utcnow()
            existing_account.username = username
            existing_account.display_name = display_name
            existing_account.avatar_url = avatar_url
            existing_account.followers_count = followers_count
            if account_info is not None:
                existing_account.account_metadata = account_info
            
            db.commit()
            db.refresh(existing_account)
            
            logger.info(f"Updated existing {provider} account and assigned to user {user_id}")
            account = existing_account
        else:
            # Create new account
            new_account = SocialAccount(
                user_id=user_id,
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
            account = new_account

        try:
            from app.services import notification_service as notification_service

            notification_service.notify_account_connected(
                db,
                user_id=user_id,
                provider=provider,
                username=username,
                account_id=account.id,
            )
        except Exception as notif_err:
            logger.warning("Failed to create account-connected notification: %s", notif_err)
        
        # Clean up state after successful handling
        oauth_state_store.pop(state, None)

        return _oauth_result_page(
            success=True,
            provider=provider,
            username=username,
            message=f"Your {provider} account is connected.",
        )
        
    except HTTPException as e:
        detail = e.detail if isinstance(e.detail, str) else str(e.detail)
        logger.error("OAuth callback failed for %s: %s", provider, detail)
        oauth_state_store.pop(state, None)
        return _oauth_result_page(
            success=False,
            provider=provider or "unknown",
            username="",
            message=detail,
            status_code=400,
        )
    except Exception as e:
        logger.error(f"OAuth callback failed for {provider}: {e}", exc_info=True)
        # Ensure state is removed on errors to avoid reuse
        oauth_state_store.pop(state, None)
        return _oauth_result_page(
            success=False,
            provider=provider or "unknown",
            username="",
            message=str(e),
            status_code=500,
        )


@router.post("/connect")
async def connect_account(
    provider: str = Query(..., description="Platform to connect"),
    user_id: int = Query(1, description="User ID (default: 1 for testing)")
):
    """
    Simplified connect endpoint for testing - initiates OAuth flow
    
    Args:
        provider: Platform name
        user_id: User ID
        
    Returns:
        OAuth initiation response
    """
    return initiate_oauth(provider=provider, user_id=user_id)


@router.post("/{account_id}/reconnect")
async def reconnect_account(
    account_id: int,
    db: Session = Depends(get_db)
):
    """
    Mark an account as connected and ready to use
    
    Args:
        account_id: Social account ID
        
    Returns:
        Success message
    """
    account = db.query(SocialAccount).filter(SocialAccount.id == account_id).first()
    
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    
    # Set account as connected
    account.is_connected = True
    account.is_active = True
    db.commit()
    
    logger.info(f"Reconnected social account {account_id}")
    
    return {
        "status": "connected",
        "account_id": account_id,
        "provider": account.platform.platform_type.value,
        "message": f"Account {account.username} is now connected"
    }


@router.delete("/{account_id}")
def disconnect_account(
    account_id: int,
    db: Session = Depends(get_db)
):
    """
    Disconnect a social media account
    
    Args:
        account_id: Social account ID
        
    Returns:
        Success message
    """
    account = db.query(SocialAccount).filter(SocialAccount.id == account_id).first()
    
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    
    account.is_connected = False
    account.is_active = False
    db.commit()
    
    logger.info(f"Disconnected social account {account_id}")
    
    return {
        "status": "disconnected",
        "account_id": account_id,
        "provider": account.platform.platform_type.value
    }


@router.post("/{account_id}/sync")
async def sync_account(
    account_id: int,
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
