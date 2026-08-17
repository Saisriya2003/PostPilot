from fastapi import APIRouter, File, Form, UploadFile, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session, joinedload
from datetime import datetime
import logging
import os
import shutil
import uuid
from pathlib import Path
from urllib.parse import urlparse

from app.services.post_service import generate_caption_suggestions
from app.services.video.pipeline import analyze_video_file
from app.services.publishing_service import PublishingService
from app.services import notification_service as notification_service
from app.repositories.social_account_repository import SocialAccountRepository
from app.database.connection import get_db
from app.core import security
from app.models.base import (
    Post,
    PostStatusEnum,
    Schedule,
    PostPlatform,
    Media,
    MediaTypeEnum,
    SocialAccount,
    TeamMember,
    User,
)

logger = logging.getLogger(__name__)
router = APIRouter()


class PostIn(BaseModel):
    title: Optional[str] = None
    caption: str
    content: Optional[str] = None
    scheduled_for: Optional[str] = None
    user_id: int
    video_file_path: Optional[str] = None
    video_file_url: Optional[str] = None
    hashtags: Optional[List[str]] = None
    post_metadata: Optional[Dict[str, object]] = None
    social_account_ids: Optional[List[int]] = Field(
        None, description="IDs of exact connected SocialAccount destinations to publish to"
    )
    platform_ids: Optional[List[int]] = Field(
        None, description="Deprecated: Platform IDs for legacy compatibility. Use social_account_ids instead."
    )


class SchedulePostRequest(BaseModel):
    scheduled_for: str
    timezone: str = "UTC"
    social_account_ids: Optional[List[int]] = Field(
        None, description="IDs of exact connected SocialAccount destinations to schedule"
    )
    platform_ids: Optional[List[int]] = Field(
        None, description="Deprecated: Platform IDs for legacy compatibility. Use social_account_ids instead."
    )


class PostOut(BaseModel):
    id: int
    title: Optional[str]
    caption: str
    status: str
    user_id: int
    scheduled_for: Optional[str] = None
    created_at: str
    post_metadata: Optional[Dict] = None
    platforms: Optional[List[str]] = None
    published_at: Optional[str] = None


class PostUpdateRequest(BaseModel):
    status: Optional[str] = None
    title: Optional[str] = None
    caption: Optional[str] = None
    social_account_ids: Optional[List[int]] = None
    platform_ids: Optional[List[int]] = None


def _iso_utc(dt: Optional[datetime]) -> Optional[str]:
    if not dt:
        return None
    # Stored as naive UTC — expose with Z so browsers parse correctly
    text = dt.isoformat()
    if text.endswith("Z") or "+" in text[10:] or text.endswith("UTC"):
        return text
    return text + "Z"


def _platforms_for_post(post: Post) -> List[str]:
    names: List[str] = []
    seen = set()
    for pp in post.post_platforms or []:
        platform = getattr(pp, "platform", None)
        key = None
        if platform is not None:
            key = (
                platform.platform_type.value
                if hasattr(platform.platform_type, "value")
                else str(platform.platform_type)
            )
        if key and key not in seen:
            seen.add(key)
            names.append(key)
    if names:
        return names
    meta = post.post_metadata or {}
    captions = meta.get("platform_captions") or {}
    if isinstance(captions, dict):
        return list(captions.keys())
    return []


def _serialize_post(post: Post) -> Dict[str, Any]:
    return {
        "id": post.id,
        "title": post.title,
        "caption": post.caption,
        "status": post.status.value,
        "user_id": post.user_id,
        "scheduled_for": _iso_utc(post.scheduled_for),
        "created_at": _iso_utc(post.created_at) or "",
        "published_at": _iso_utc(post.published_at),
        "post_metadata": post.post_metadata,
        "platforms": _platforms_for_post(post),
    }


class CaptionSuggestionRequest(BaseModel):
    media_type: str = "video"
    tone: str = "Professional"
    mode: str = "generate"
    existing_caption: str | None = None


class CaptionSuggestionResponse(BaseModel):
    caption: str
    hashtags: List[str]
    cta: str


class VideoAnalysisResponse(BaseModel):
    caption: str
    hashtags: List[str]
    title: str
    cta: str
    emojiSuggestions: List[str]
    analysis: dict


from app.services import rbac_service
from app.services.rbac_service import Permission


def _enforce_post_tenant_and_permission(
    db: Session,
    current_user: User,
    post: Post,
    permission: Permission | str
):
    """
    Enforces tenant boundaries and permission capabilities.
    Super Admin has platform authority across any tenant.
    Normal tenant roles must belong to post.organization_id.
    """
    if current_user.is_superuser or getattr(current_user, "role", "") == "super_admin":
        return
    
    membership = rbac_service.get_user_workspace_membership(db, current_user.id, post.organization_id)
    if not membership or membership.organization_id != post.organization_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Forbidden: Access denied to organization post {post.id}"
        )
    
    rbac_service.require_permission(db, current_user.id, post.organization_id, permission)


def _resolve_creator_tenant_and_permission(
    db: Session,
    current_user: User,
    permission: Permission | str
) -> int:
    """
    Resolves organization_id for post creation and checks permission.
    """
    if current_user.is_superuser or getattr(current_user, "role", "") == "super_admin":
        membership = rbac_service.get_user_workspace_membership(db, current_user.id)
        return membership.organization_id if membership else 1

    membership = rbac_service.get_user_workspace_membership(db, current_user.id)
    if not membership:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden: No active organization membership found for current user"
        )
    
    rbac_service.require_permission(db, current_user.id, membership.organization_id, permission)
    return membership.organization_id


@router.get("/", response_model=List[PostOut])
def list_posts(
    status: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    user_id: Optional[int] = None,
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(security.get_current_user),
    db: Session = Depends(get_db),
):
    """List posts with optional filters, scoped to user organization."""
    try:
        query = db.query(Post).options(
            joinedload(Post.post_platforms).joinedload(PostPlatform.platform)
        )

        if not current_user.is_superuser:
            membership = rbac_service.get_user_workspace_membership(db, current_user.id)
            if membership and membership.organization_id:
                query = query.filter(Post.organization_id == membership.organization_id)
            else:
                query = query.filter(Post.user_id == current_user.id)
        elif user_id is not None:
            query = query.filter(Post.user_id == user_id)

        if status:
            try:
                status_enum = PostStatusEnum(status)
                query = query.filter(Post.status == status_enum)
            except ValueError:
                raise HTTPException(400, f"Invalid status: {status}")

        if start_date and end_date:
            start_dt = datetime.fromisoformat(start_date.replace("Z", "+00:00"))
            end_dt = datetime.fromisoformat(end_date.replace("Z", "+00:00"))
            query = query.filter(Post.scheduled_for >= start_dt, Post.scheduled_for <= end_dt)

        posts = query.order_by(Post.created_at.desc()).offset(skip).limit(limit).all()
        return [_serialize_post(post) for post in posts]

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to list posts: {e}", exc_info=True)
        raise HTTPException(500, f"Failed to list posts: {str(e)}")


@router.patch("/{post_id}", response_model=PostOut)
def update_post(
    post_id: int,
    payload: PostUpdateRequest,
    current_user: User = Depends(security.get_current_user),
    db: Session = Depends(get_db),
):
    """Update post fields (e.g. cancel schedule by setting status=draft)."""
    try:
        post = (
            db.query(Post)
            .options(joinedload(Post.post_platforms).joinedload(PostPlatform.platform))
            .filter(Post.id == post_id)
            .first()
        )
        if not post:
            raise HTTPException(404, "Post not found")

        _enforce_post_tenant_and_permission(db, current_user, post, Permission.POSTS_EDIT)

        if payload.title is not None:
            post.title = payload.title
        if payload.caption is not None:
            post.caption = payload.caption
        
        # Resolve and validate updated social accounts (Permissions & Validation)
        has_accounts_change = (payload.social_account_ids is not None) or (payload.platform_ids is not None)
        if has_accounts_change:
            social_accounts = []
            if payload.social_account_ids is not None:
                social_accounts = (
                    db.query(SocialAccount)
                    .filter(
                        SocialAccount.user_id == post.user_id,
                        SocialAccount.id.in_(payload.social_account_ids)
                    )
                    .all()
                )
                if len(social_accounts) != len(payload.social_account_ids):
                    raise HTTPException(status_code=403, detail="Not authorized to use one or more selected social accounts")
                for acc in social_accounts:
                    if not acc.is_connected or not acc.is_active:
                        raise HTTPException(status_code=400, detail=f"Social account '{acc.username}' is disconnected or inactive")
            elif payload.platform_ids is not None:
                social_accounts = (
                    db.query(SocialAccount)
                    .filter(
                        SocialAccount.user_id == post.user_id,
                        SocialAccount.platform_id.in_(payload.platform_ids),
                        SocialAccount.is_connected == True,
                        SocialAccount.is_active == True
                    )
                    .all()
                )
            
            # Rebuild PostPlatform and Schedule associations if post is scheduled
            db.query(PostPlatform).filter(PostPlatform.post_id == post.id).delete()
            for acc in social_accounts:
                post_platform = PostPlatform(
                    post_id=post.id,
                    platform_id=acc.platform_id,
                    social_account_id=acc.id,
                    status=PostStatusEnum.DRAFT if post.status == PostStatusEnum.DRAFT else PostStatusEnum.SCHEDULED
                )
                db.add(post_platform)

            if post.status == PostStatusEnum.SCHEDULED and post.scheduled_for:
                db.query(Schedule).filter(Schedule.post_id == post.id, Schedule.is_sent == False).delete()
                for acc in social_accounts:
                    schedule = Schedule(
                        post_id=post.id,
                        social_account_id=acc.id,
                        scheduled_at=post.scheduled_for,
                    )
                    db.add(schedule)

        if payload.status is not None:
            try:
                new_status = PostStatusEnum(payload.status)
            except ValueError:
                raise HTTPException(400, f"Invalid status: {payload.status}")
            post.status = new_status
            if new_status == PostStatusEnum.DRAFT:
                post.scheduled_for = None
                schedules = db.query(Schedule).filter(Schedule.post_id == post_id).all()
                for schedule in schedules:
                    schedule.is_sent = True
                    schedule.error_message = "Cancelled by user"

        db.commit()
        db.refresh(post)
        return _serialize_post(post)
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to update post: {e}", exc_info=True)
        raise HTTPException(500, f"Failed to update post: {str(e)}")


@router.delete("/{post_id}")
def delete_post(
    post_id: int,
    current_user: User = Depends(security.get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a post."""
    try:
        post = db.query(Post).filter(Post.id == post_id).first()
        if not post:
            raise HTTPException(404, "Post not found")

        _enforce_post_tenant_and_permission(db, current_user, post, Permission.POSTS_DELETE)

        db.delete(post)
        db.commit()
        return {"ok": True, "id": post_id}
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to delete post: {e}", exc_info=True)
        raise HTTPException(500, f"Failed to delete post: {str(e)}")


@router.post("/", response_model=PostOut)
def create_post(
    payload: PostIn,
    current_user: User = Depends(security.get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new post with optional media."""
    try:
        org_id = _resolve_creator_tenant_and_permission(db, current_user, Permission.POSTS_CREATE)
        creator_user_id = current_user.id
        membership = db.query(TeamMember).filter(
            TeamMember.user_id == creator_user_id,
            TeamMember.status == "active"
        ).first()
        org_id = membership.organization_id if membership else None

        # 1. Resolve and validate social accounts (Permissions & Validation)
        social_accounts = []
        if payload.social_account_ids:
            social_accounts = (
                db.query(SocialAccount)
                .filter(
                    SocialAccount.user_id == creator_user_id,
                    SocialAccount.id.in_(payload.social_account_ids)
                )
                .all()
            )
            if len(social_accounts) != len(payload.social_account_ids):
                raise HTTPException(status_code=403, detail="Not authorized to use one or more selected social accounts")
            
            for acc in social_accounts:
                if not acc.is_connected or not acc.is_active:
                    raise HTTPException(status_code=400, detail=f"Social account '{acc.username}' is disconnected or inactive")
        elif payload.platform_ids:
            social_accounts = (
                db.query(SocialAccount)
                .filter(
                    SocialAccount.user_id == creator_user_id,
                    SocialAccount.platform_id.in_(payload.platform_ids),
                    SocialAccount.is_connected == True,
                    SocialAccount.is_active == True
                )
                .all()
            )

        post_metadata = payload.post_metadata or {}
        if payload.hashtags:
            post_metadata["hashtags"] = payload.hashtags

        post = Post(
            user_id=creator_user_id,
            organization_id=org_id,
            title=payload.title,
            caption=payload.caption,
            content=payload.content,
            status=PostStatusEnum.DRAFT,
            scheduled_for=payload.scheduled_for,
            post_metadata=post_metadata,
        )

        db.add(post)
        db.flush()

        # Create draft PostPlatform associations for the selected social accounts
        for acc in social_accounts:
            post_platform = PostPlatform(
                post_id=post.id,
                platform_id=acc.platform_id,
                social_account_id=acc.id,
                status=PostStatusEnum.DRAFT
            )
            db.add(post_platform)

        if payload.video_file_path and os.path.exists(payload.video_file_path):
            file_size = os.path.getsize(payload.video_file_path)
            filename = os.path.basename(payload.video_file_path)
            file_url = payload.video_file_url
            if not file_url:
                # Build public URL from path so Instagram/Facebook can fetch it
                normalized = payload.video_file_path.replace("\\", "/")
                if "/uploads/" in normalized:
                    relative = "uploads/" + normalized.split("/uploads/", 1)[1]
                else:
                    relative = f"uploads/videos/{filename}"
                file_url = f"{_public_base_url()}/{relative}"

            media = Media(
                user_id=payload.user_id,
                post_id=post.id,
                filename=filename,
                original_filename=filename,
                file_path=payload.video_file_path,
                file_url=file_url,
                media_type=MediaTypeEnum.VIDEO,
                mime_type="video/mp4",
                file_size=file_size,
                storage_provider="local",
            )
            db.add(media)

        db.commit()
        db.refresh(post)

        logger.info(f"Created post {post.id} for user {payload.user_id}")
        post = (
            db.query(Post)
            .options(joinedload(Post.post_platforms).joinedload(PostPlatform.platform))
            .filter(Post.id == post.id)
            .first()
        )
        return _serialize_post(post)

    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to create post: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to create post: {str(e)}")


@router.post("/{post_id}/schedule", response_model=PostOut)
def schedule_post(
    post_id: int,
    schedule_data: SchedulePostRequest,
    current_user: User = Depends(security.get_current_user),
    db: Session = Depends(get_db),
):
    """Schedule a draft post for publishing at a specific date/time."""
    try:
        post = db.query(Post).filter(Post.id == post_id).first()
        if not post:
            raise HTTPException(404, "Post not found")

        _enforce_post_tenant_and_permission(db, current_user, post, Permission.POSTS_SCHEDULE)

        if post.status not in (PostStatusEnum.DRAFT, PostStatusEnum.SCHEDULED):
            raise HTTPException(
                400,
                f"Can only schedule draft or scheduled posts. Current status: {post.status.value}",
            )

        scheduled_dt = datetime.fromisoformat(schedule_data.scheduled_for.replace("Z", "+00:00"))
        now_utc = datetime.utcnow()
        if scheduled_dt.replace(tzinfo=None) <= now_utc:
            raise HTTPException(400, "Scheduled time must be in the future")

        timezone = schedule_data.timezone or "UTC"
        post.scheduled_for = scheduled_dt.replace(tzinfo=None)
        post.status = PostStatusEnum.SCHEDULED

        # Resolve and validate social accounts (Permissions & Validation)
        social_accounts = []
        if schedule_data.social_account_ids:
            social_accounts = (
                db.query(SocialAccount)
                .filter(
                    SocialAccount.user_id == post.user_id,
                    SocialAccount.id.in_(schedule_data.social_account_ids)
                )
                .all()
            )
            if len(social_accounts) != len(schedule_data.social_account_ids):
                raise HTTPException(status_code=403, detail="Not authorized to use one or more selected social accounts")
            
            for acc in social_accounts:
                if not acc.is_connected or not acc.is_active:
                    raise HTTPException(status_code=400, detail=f"Social account '{acc.username}' is disconnected or inactive")
        elif schedule_data.platform_ids:
            social_accounts = (
                db.query(SocialAccount)
                .filter(
                    SocialAccount.user_id == post.user_id,
                    SocialAccount.platform_id.in_(schedule_data.platform_ids),
                    SocialAccount.is_connected == True,
                    SocialAccount.is_active == True
                )
                .all()
            )

        if not social_accounts:
            raise HTTPException(status_code=400, detail="Please select at least one connected social account to schedule.")

        # Rebuild PostPlatform and Schedule associations
        db.query(PostPlatform).filter(PostPlatform.post_id == post.id).delete()
        db.query(Schedule).filter(Schedule.post_id == post.id).delete()
        
        for acc in social_accounts:
            # 1. Add post-platform target state
            post_platform = PostPlatform(
                post_id=post.id,
                platform_id=acc.platform_id,
                social_account_id=acc.id,
                status=PostStatusEnum.SCHEDULED,
            )
            db.add(post_platform)
            
            # 2. Add independent Schedule record
            schedule = Schedule(
                post_id=post.id,
                social_account_id=acc.id,
                scheduled_at=scheduled_dt.replace(tzinfo=None),
                timezone=timezone,
            )
            db.add(schedule)

        db.commit()
        post = (
            db.query(Post)
            .options(joinedload(Post.post_platforms).joinedload(PostPlatform.platform))
            .filter(Post.id == post_id)
            .first()
        )
        try:
            notification_service.notify_post_scheduled(db, post)
        except Exception as notif_err:  # noqa: BLE001
            logger.warning("Failed to create schedule notification: %s", notif_err)
        return _serialize_post(post)

    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to schedule post: {e}", exc_info=True)
        raise HTTPException(500, f"Failed to schedule post: {str(e)}")


@router.post("/upload", response_model=VideoAnalysisResponse)
async def upload_media(
    file: UploadFile = File(...),
    tone: str = Form("Professional"),
    mode: str = Form("generate"),
    existing_caption: str | None = Form(None),
):
    return await analyze_video_file(file, tone=tone, mode=mode, existing_caption=existing_caption)


def _public_base_url() -> str:
    """Public HTTPS base URL used by Meta to fetch uploaded media."""
    explicit = os.getenv("PUBLIC_BASE_URL", "").rstrip("/")
    if explicit:
        return explicit

    redirect = os.getenv("META_REDIRECT_URI", "")
    if redirect:
        parsed = urlparse(redirect)
        if parsed.scheme and parsed.netloc:
            return f"{parsed.scheme}://{parsed.netloc}"

    return "http://localhost:8000"


def _detect_media_type(content_type: str | None, filename: str) -> MediaTypeEnum:
    ct = (content_type or "").lower()
    name = (filename or "").lower()
    if ct.startswith("image/") or name.endswith((".jpg", ".jpeg", ".png", ".gif", ".webp")):
        return MediaTypeEnum.IMAGE
    if ct.startswith("video/") or name.endswith((".mp4", ".mov", ".avi", ".mkv", ".webm")):
        return MediaTypeEnum.VIDEO
    return MediaTypeEnum.VIDEO


@router.post("/upload-and-publish")
async def upload_and_publish(
    file: UploadFile = File(..., description="Image or video to post"),
    caption: str = Form(..., description="Post caption"),
    user_id: Optional[int] = Form(None, description="Deprecated client user ID; ignored for authorization"),
    platform_ids: Optional[str] = Form(None, description="Comma-separated platform IDs (for backwards compatibility)"),
    social_account_ids: Optional[str] = Form(None, description="Comma-separated social account IDs to publish to"),
    title: Optional[str] = Form(None, description="Optional post title"),
    hashtags: Optional[str] = Form(None, description="Optional comma-separated hashtags"),
    current_user: User = Depends(security.get_current_user),
    db: Session = Depends(get_db),
):
    """
    Upload a media file, create a post, and publish it in one step.
    Identity derived strictly from JWT current_user.
    """
    try:
        org_id = _resolve_creator_tenant_and_permission(db, current_user, Permission.POSTS_PUBLISH)
        user_id = current_user.id

        parsed_social_account_ids: List[int] = []
        if social_account_ids:
            for part in social_account_ids.split(","):
                part = part.strip()
                if part:
                    parsed_social_account_ids.append(int(part))

        parsed_platform_ids: List[int] = []
        if platform_ids:
            for part in platform_ids.split(","):
                part = part.strip()
                if part:
                    parsed_platform_ids.append(int(part))

        # Validate and enforce permissions on selected social accounts
        social_accounts = []
        if parsed_social_account_ids:
            social_accounts = (
                db.query(SocialAccount)
                .filter(
                    SocialAccount.user_id == user_id,
                    SocialAccount.id.in_(parsed_social_account_ids)
                )
                .all()
            )
            if len(social_accounts) != len(parsed_social_account_ids):
                raise HTTPException(status_code=403, detail="Not authorized to use one or more selected social accounts")
            
            for acc in social_accounts:
                if not acc.is_connected or not acc.is_active:
                    raise HTTPException(status_code=400, detail=f"Social account '{acc.username}' is disconnected or inactive")
        elif parsed_platform_ids:
            social_accounts = (
                db.query(SocialAccount)
                .filter(
                    SocialAccount.user_id == user_id,
                    SocialAccount.platform_id.in_(parsed_platform_ids),
                    SocialAccount.is_connected == True,
                    SocialAccount.is_active == True
                )
                .all()
            )
        
        if not social_accounts:
            raise HTTPException(status_code=400, detail="Please select at least one connected social account to publish.")

        social_account_ids_to_use = [acc.id for acc in social_accounts]

        media_type = _detect_media_type(file.content_type, file.filename or "")
        subdir = "videos" if media_type == MediaTypeEnum.VIDEO else "images"
        upload_dir = Path("uploads") / subdir
        upload_dir.mkdir(parents=True, exist_ok=True)

        original_name = file.filename or "upload.bin"
        ext = Path(original_name).suffix or (".mp4" if media_type == MediaTypeEnum.VIDEO else ".jpg")
        unique_name = f"{uuid.uuid4().hex}{ext}"
        file_path = upload_dir / unique_name

        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        file_size = os.path.getsize(file_path)
        public_url = f"{_public_base_url()}/uploads/{subdir}/{unique_name}"

        tag_list = [t.strip().lstrip("#") for t in (hashtags or "").split(",") if t.strip()]
        post_metadata: Dict[str, Any] = {}
        if tag_list:
            post_metadata["hashtags"] = tag_list

        post = Post(
            user_id=user_id,
            organization_id=org_id,
            title=title or (caption[:80] if caption else "Uploaded post"),
            caption=caption,
            content=caption,
            status=PostStatusEnum.DRAFT,
            post_metadata=post_metadata or None,
        )
        db.add(post)
        db.flush()

        media = Media(
            user_id=user_id,
            post_id=post.id,
            filename=unique_name,
            original_filename=original_name,
            file_path=str(file_path).replace("\\", "/"),
            file_url=public_url,
            media_type=media_type,
            mime_type=file.content_type
            or ("video/mp4" if media_type == MediaTypeEnum.VIDEO else "image/jpeg"),
            file_size=file_size,
            storage_provider="local",
        )
        db.add(media)
        db.commit()
        db.refresh(post)

        logger.info(
            "Created post %s with media %s; publishing to social accounts %s",
            post.id,
            public_url,
            social_account_ids_to_use,
        )

        publishing_service = PublishingService(db)
        result = await publishing_service.publish_post(
            post_id=post.id,
            social_account_ids=social_account_ids_to_use,
        )

        return {
            "post_id": post.id,
            "file_path": str(file_path).replace("\\", "/"),
            "file_url": public_url,
            "media_type": media_type.value,
            "publish_result": result,
        }

    except HTTPException:
        db.rollback()
        raise
    except ValueError as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        db.rollback()
        logger.error(f"upload-and-publish failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"upload-and-publish failed: {str(e)}")


@router.post("/caption-suggestions", response_model=CaptionSuggestionResponse)
def caption_suggestions(payload: CaptionSuggestionRequest):
    return generate_caption_suggestions(
        payload.media_type, payload.tone, payload.mode, payload.existing_caption
    )


@router.post("/video-analysis", response_model=VideoAnalysisResponse)
async def video_analysis(
    file: UploadFile = File(...),
    tone: str = Form("Professional"),
    mode: str = Form("generate"),
    existing_caption: str | None = Form(None),
):
    return await analyze_video_file(
        file, tone=tone, mode=mode, existing_caption=existing_caption
    )


@router.post("/{post_id}/publish")
async def publish_post(
    post_id: int,
    social_account_ids: Optional[List[int]] = Query(
        None, description="Social Account IDs to publish to"
    ),
    platform_ids: Optional[List[int]] = Query(
        None, description="Platform IDs to publish to (backward compatibility)"
    ),
    current_user: User = Depends(security.get_current_user),
    db: Session = Depends(get_db),
):
    """Publish a post to selected social media platforms / accounts."""
    try:
        logger.info(f"Publish endpoint called for post {post_id} with social_account_ids: {social_account_ids}, platform_ids: {platform_ids}")

        # Get post to find user_id
        post = db.query(Post).filter(Post.id == post_id).first()
        if not post:
            raise ValueError(f"Post {post_id} not found")

        _enforce_post_tenant_and_permission(db, current_user, post, Permission.POSTS_PUBLISH)

        # Resolve social accounts from social_account_ids (precedence), platform_ids, or all active connected ones
        social_accounts = []
        if social_account_ids:
            # Normalize duplicates while preserving order
            normalized_ids = list(dict.fromkeys(social_account_ids))
            for acc_id in normalized_ids:
                acc = SocialAccountRepository.resolve_user_social_account(
                    db=db, user_id=post.user_id, social_account_id=acc_id
                )
                social_accounts.append(acc)
        elif platform_ids:
            # LEGACY_PLATFORM_ID_COMPATIBILITY fallback path
            social_accounts = (
                db.query(SocialAccount)
                .filter(
                    SocialAccount.user_id == post.user_id,
                    SocialAccount.platform_id.in_(platform_ids),
                    SocialAccount.is_connected == True,
                    SocialAccount.is_active == True
                )
                .all()
            )
        else:
            # Fallback: publish to all active connected accounts of the user
            social_accounts = (
                db.query(SocialAccount)
                .filter(
                    SocialAccount.user_id == post.user_id,
                    SocialAccount.is_connected == True,
                    SocialAccount.is_active == True
                )
                .all()
            )

        if not social_accounts:
            raise ValueError("No connected social accounts found to publish.")

        social_account_ids_to_use = [acc.id for acc in social_accounts]

        publishing_service = PublishingService(db)
        result = await publishing_service.publish_post(
            post_id=post_id,
            social_account_ids=social_account_ids_to_use,
        )

        try:
            post = db.query(Post).filter(Post.id == post_id).first()
            if post:
                notification_service.notify_post_publish_result(
                    db,
                    post,
                    overall_status=result.get("overall_status", "failed"),
                    platforms=result.get("platforms") or [],
                )
        except Exception as notif_err:  # noqa: BLE001
            logger.warning("Failed to create publish notification: %s", notif_err)

        logger.info(f"Publish result: {result}")
        return result

    except HTTPException:
        db.rollback()
        raise
    except ValueError as e:
        logger.error(f"ValueError in publish_post: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to publish post {post_id}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to publish post: {str(e)}")


@router.get("/{post_id}/status")
def get_post_status(post_id: int, db: Session = Depends(get_db)):
    """Get post publication status across all platforms."""
    post = db.query(Post).filter(Post.id == post_id).first()

    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    platform_statuses = []
    for post_platform in post.post_platforms:
        platform_statuses.append(
            {
                "platform": post_platform.platform.platform_type.value,
                "platform_id": post_platform.platform_id,
                "status": post_platform.status.value,
                "published_at": post_platform.published_at.isoformat()
                if post_platform.published_at
                else None,
                "external_url": post_platform.external_url,
                "error_message": post_platform.error_message,
                "retry_count": post_platform.retry_count,
            }
        )

    return {
        "post_id": post_id,
        "title": post.title,
        "caption": post.caption,
        "overall_status": post.status.value,
        "published_at": post.published_at.isoformat() if post.published_at else None,
        "platforms": platform_statuses,
    }


class PreviewResponse(BaseModel):
    account_id: int
    platform: str
    username: str
    display_name: str
    preview_text: str


@router.post("/{post_id}/preview", response_model=List[PreviewResponse])
def preview_post(
    post_id: int,
    social_account_ids: Optional[List[int]] = Query(None, description="Social account IDs to preview"),
    platform_ids: Optional[List[int]] = Query(None, description="Platform IDs to preview"),
    db: Session = Depends(get_db)
):
    """Generate formatted mock previews for selected platforms or social accounts."""
    post = db.query(Post).filter(Post.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
        
    social_accounts = []
    if social_account_ids:
        social_accounts = (
            db.query(SocialAccount)
            .filter(
                SocialAccount.user_id == post.user_id,
                SocialAccount.id.in_(social_account_ids)
            )
            .all()
        )
        if len(social_accounts) != len(social_account_ids):
            raise HTTPException(status_code=403, detail="Not authorized to use one or more selected social accounts")
    elif platform_ids:
        social_accounts = (
            db.query(SocialAccount)
            .filter(
                SocialAccount.user_id == post.user_id,
                SocialAccount.platform_id.in_(platform_ids),
                SocialAccount.is_connected == True,
                SocialAccount.is_active == True
            )
            .all()
        )
    else:
        social_accounts = (
            db.query(SocialAccount)
            .filter(
                SocialAccount.user_id == post.user_id,
                SocialAccount.is_connected == True,
                SocialAccount.is_active == True
            )
            .all()
        )
        
    previews = []
    publishing_service = PublishingService(db)
    
    for acc in social_accounts:
        platform_type = acc.platform.platform_type.value
        
        formatted_caption = publishing_service.format_caption_with_hashtags(
            caption=post.caption,
            hashtags=post.post_metadata.get("hashtags", []) if post.post_metadata else [],
            platform=platform_type
        )
        
        previews.append(
            PreviewResponse(
                account_id=acc.id,
                platform=platform_type,
                username=acc.username,
                display_name=acc.display_name,
                preview_text=formatted_caption
            )
        )
        
    return previews

