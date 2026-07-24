from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from pydantic import BaseModel, Field
from typing import Any, Dict, List, Optional
import logging

from app.services.video.pipeline import analyze_video_file
from app.services.video.caption_service import generate_platform_captions_batch

router = APIRouter()
logger = logging.getLogger(__name__)


class PlatformCaptionRequest(BaseModel):
    insights: Dict[str, Any] = Field(default_factory=dict)
    platforms: List[str] = Field(default_factory=list)
    tone: str = "Professional"
    hashtag_count: Optional[int] = Field(
        default=None,
        ge=1,
        le=30,
        description="Optional target hashtag count (capped per platform)",
    )


@router.post("/upload")
async def upload(file: UploadFile = File(...)):
    """
    Upload and save video file permanently
    Returns saved file path and basic file information
    """
    import os
    import shutil
    from pathlib import Path
    
    try:
        # Create uploads directory if it doesn't exist
        upload_dir = Path("uploads/videos")
        upload_dir.mkdir(parents=True, exist_ok=True)
        
        # Generate unique filename
        import uuid
        file_extension = Path(file.filename).suffix
        unique_filename = f"{uuid.uuid4().hex}{file_extension}"
        file_path = upload_dir / unique_filename
        
        # Save the uploaded file
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        logger.info(f"Video file uploaded successfully: {file_path}")

        # Public HTTPS URL for Meta (Instagram/Facebook) to fetch media via ngrok
        from urllib.parse import urlparse

        public_base = (os.getenv("PUBLIC_BASE_URL") or "").rstrip("/")
        if not public_base:
            redirect = os.getenv("META_REDIRECT_URI", "")
            parsed = urlparse(redirect) if redirect else None
            if parsed and parsed.scheme and parsed.netloc:
                public_base = f"{parsed.scheme}://{parsed.netloc}"
        if not public_base:
            public_base = "http://localhost:8000"

        file_url = f"{public_base}/uploads/videos/{unique_filename}"

        return {
            "filename": file.filename,
            "content_type": file.content_type,
            "file_path": str(file_path).replace("\\", "/"),
            "file_url": file_url,
            "size": os.path.getsize(file_path),
        }
    
    except Exception as e:
        logger.error(f"Failed to upload file: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to upload file: {str(e)}")


@router.post("/analyze-video")
async def analyze_video(
    file: UploadFile = File(...),
    tone: str = Form("Professional"),
    mode: str = Form("generate"),
    existing_caption: Optional[str] = Form(None),
    language: str = Form("en"),
    platform: str = Form("generic"),
    enable_diarization: bool = Form(False),
    use_llm_caption: bool = Form(False),
    fast_mode: bool = Form(True),
):
    """
    Video analysis endpoint.

    Fast mode (default): transcript + draft caption only.
    Skips BLIP/OCR so Create Post does not hang on model downloads.

    For platform-specific captions, call /generate-platform-captions with the
    returned analysis insights.
    """
    try:
        logger.info(f"📹 Analyzing video: {file.filename}")
        logger.info(
            "Settings - Tone: %s, Mode: %s, Language: %s, Diarization: %s, LLM caption: %s, Fast: %s",
            tone,
            mode,
            language,
            enable_diarization,
            use_llm_caption,
            fast_mode,
        )
        
        # Validate file type
        if not file.content_type or not file.content_type.startswith("video/"):
            raise HTTPException(
                status_code=400,
                detail=f"Invalid file type: {file.content_type}. Expected video file."
            )
        
        # Process video through analysis pipeline
        result = await analyze_video_file(
            upload_file=file,
            tone=tone,
            mode=mode,
            existing_caption=existing_caption,
            language=language,
            enable_diarization=enable_diarization,
            platform=platform,
            use_llm_caption=use_llm_caption,
            fast_mode=fast_mode,
        )
        
        logger.info(f"✅ Video analysis completed for {file.filename}")
        return {
            "success": True,
            "filename": file.filename,
            **result
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Video analysis failed: {e}")
        logger.exception(e)
        raise HTTPException(
            status_code=500,
            detail=f"Video analysis failed: {str(e)}"
        )


@router.post("/generate-platform-captions")
async def generate_platform_captions(payload: PlatformCaptionRequest):
    """
    Fast platform-specific caption + hashtag generation from cached video insights.
    One Gemini call covers all selected platforms (no video re-upload / re-analysis).
    """
    try:
        platforms = [p.strip().lower() for p in (payload.platforms or []) if p and str(p).strip()]
        if not platforms:
            raise HTTPException(status_code=400, detail="At least one platform is required")

        insights = payload.insights or {}
        if not any(
            [
                insights.get("transcript"),
                insights.get("descriptions"),
                insights.get("on_screen_text"),
                insights.get("audio_summary"),
            ]
        ):
            raise HTTPException(
                status_code=400,
                detail="insights must include transcript, descriptions, or on_screen_text from analyze-video",
            )

        logger.info("⚡ Generating captions for platforms: %s", platforms)
        platform_results = generate_platform_captions_batch(
            insights=insights,
            platforms=platforms,
            tone=payload.tone or "Professional",
            hashtag_count=payload.hashtag_count,
        )

        return {
            "success": True,
            "tone": payload.tone,
            "platforms": platform_results,
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error("❌ Platform caption generation failed: %s", e)
        logger.exception(e)
        raise HTTPException(
            status_code=500,
            detail=f"Platform caption generation failed: {str(e)}",
        )
