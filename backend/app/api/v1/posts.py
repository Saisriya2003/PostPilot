from fastapi import APIRouter, File, Form, UploadFile, Depends, HTTPException, Query
from pydantic import BaseModel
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
from app.database.connection import get_db
from app.models.base import (
    Post,
    PostStatusEnum,
    Schedule,
    PostPlatform,
    Media,
    MediaTypeEnum,
    SocialAccount,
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


class SchedulePostRequest(BaseModel):
    scheduled_for: str
    timezone: str = "UTC"
    platform_ids: List[int]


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


@router.get("/", response_model=List[PostOut])
def list_posts(
    status: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    user_id: Optional[int] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    """List posts with optional filters."""
    try:
        query = db.query(Post).options(
            joinedload(Post.post_platforms).joinedload(PostPlatform.platform)
        )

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

        if user_id is not None:
            query = query.filter(Post.user_id == user_id)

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

        if payload.title is not None:
            post.title = payload.title
        if payload.caption is not None:
            post.caption = payload.caption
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
def delete_post(post_id: int, db: Session = Depends(get_db)):
    """Delete a post."""
    try:
        post = db.query(Post).filter(Post.id == post_id).first()
        if not post:
            raise HTTPException(404, "Post not found")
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
def create_post(payload: PostIn, db: Session = Depends(get_db)):
    """Create a new post with optional media."""
    try:
        post_metadata = payload.post_metadata or {}
        if payload.hashtags:
            post_metadata["hashtags"] = payload.hashtags

        post = Post(
            user_id=payload.user_id,
            title=payload.title,
            caption=payload.caption,
            content=payload.content,
            status=PostStatusEnum.DRAFT,
            scheduled_for=payload.scheduled_for,
            post_metadata=post_metadata,
        )

        db.add(post)
        db.flush()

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

    except Exception as e:
        db.rollback()
        logger.error(f"Failed to create post: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to create post: {str(e)}")


@router.post("/{post_id}/schedule", response_model=PostOut)
def schedule_post(
    post_id: int,
    schedule_data: SchedulePostRequest,
    db: Session = Depends(get_db),
):
    """Schedule a draft post for publishing at a specific date/time."""
    try:
        post = db.query(Post).filter(Post.id == post_id).first()
        if not post:
            raise HTTPException(404, "Post not found")

        if post.status != PostStatusEnum.DRAFT:
            raise HTTPException(
                400,
                f"Can only schedule draft posts. Current status: {post.status.value}",
            )

        scheduled_dt = datetime.fromisoformat(schedule_data.scheduled_for.replace("Z", "+00:00"))
        now_utc = datetime.utcnow()
        if scheduled_dt.replace(tzinfo=None) <= now_utc:
            raise HTTPException(400, "Scheduled time must be in the future")

        timezone = schedule_data.timezone or "UTC"
        post.scheduled_for = scheduled_dt.replace(tzinfo=None)
        post.status = PostStatusEnum.SCHEDULED

        schedule = Schedule(
            post_id=post.id,
            scheduled_at=scheduled_dt.replace(tzinfo=None),
            timezone=timezone,
        )
        db.add(schedule)

        for platform_id in schedule_data.platform_ids:
            social_account = (
                db.query(SocialAccount)
                .filter(
                    SocialAccount.user_id == post.user_id,
                    SocialAccount.platform_id == platform_id,
                    SocialAccount.is_connected == True,
                )
                .first()
            )
            if not social_account:
                raise HTTPException(400, f"No connected account found for platform {platform_id}")

            existing = (
                db.query(PostPlatform)
                .filter(
                    PostPlatform.post_id == post.id,
                    PostPlatform.platform_id == platform_id,
                    PostPlatform.social_account_id == social_account.id,
                )
                .first()
            )
            if not existing:
                post_platform = PostPlatform(
                    post_id=post.id,
                    platform_id=platform_id,
                    social_account_id=social_account.id,
                    status=PostStatusEnum.SCHEDULED,
                )
                db.add(post_platform)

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
    user_id: int = Form(1, description="User ID"),
    platform_ids: str = Form("1,2", description="Comma-separated platform IDs (1=instagram, 2=facebook)"),
    title: Optional[str] = Form(None, description="Optional post title"),
    hashtags: Optional[str] = Form(None, description="Optional comma-separated hashtags"),
    db: Session = Depends(get_db),
):
    """
    Upload a media file, create a post, and publish it in one step.

    Swagger:
    1. Choose file
    2. Set caption
    3. Set platform_ids (`1` Instagram, `2` Facebook, `1,2` both)
    4. Execute
    """
    try:
        parsed_platform_ids: List[int] = []
        for part in (platform_ids or "").split(","):
            part = part.strip()
            if part:
                parsed_platform_ids.append(int(part))
        if not parsed_platform_ids:
            raise HTTPException(status_code=400, detail="platform_ids is required (e.g. 1,2)")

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
            "Created post %s with media %s; publishing to platforms %s",
            post.id,
            public_url,
            parsed_platform_ids,
        )

        publishing_service = PublishingService(db)
        result = await publishing_service.publish_post(
            post_id=post.id,
            platform_ids=parsed_platform_ids,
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
    platform_ids: Optional[List[int]] = Query(
        None, description="Platform IDs to publish to (None = all connected)"
    ),
    db: Session = Depends(get_db),
):
    """Publish a post to selected social media platforms."""
    try:
        logger.info(f"Publish endpoint called for post {post_id} with platform_ids: {platform_ids}")

        publishing_service = PublishingService(db)
        result = await publishing_service.publish_post(
            post_id=post_id,
            platform_ids=platform_ids,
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

    except ValueError as e:
        logger.error(f"ValueError in publish_post: {e}")
        raise HTTPException(status_code=404, detail=str(e))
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
