import logging
import os
import shutil
import uuid
from pathlib import Path
from tempfile import gettempdir
from typing import Any, Dict, Optional

from fastapi import UploadFile

from .aggregator import aggregate_video_insights
from .caption_service import generate_caption_from_insights
from .frame_extractor import extract_frames, get_video_duration, save_upload_to_temp
from .frame_selector import select_key_frames
from .transcript_service import transcribe_audio_with_diarization

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


async def analyze_video_file(
    upload_file: UploadFile,
    tone: str = "Professional",
    mode: str = "generate",
    existing_caption: Optional[str] = None,
    language: str = "en",
    enable_diarization: bool = False,
    platform: str = "generic",
    use_llm_caption: bool = False,
    fast_mode: bool = True,
) -> Dict[str, Any]:
    """
    Video analysis pipeline.

    Fast mode (default): transcript + lightweight draft caption.
    Skips BLIP/OCR downloads that commonly freeze the Create Post UI.
    """
    job_id = uuid.uuid4().hex
    temp_root = Path(gettempdir()) / "social_media_video_analysis" / job_id
    video_path = temp_root / upload_file.filename
    frame_dir = temp_root / "frames"

    try:
        # Step 1: Save uploaded file
        save_upload_to_temp(upload_file, video_path)
        duration_seconds = get_video_duration(video_path)
        logger.info("Saved upload: %s, duration: %s", upload_file.filename, duration_seconds)

        # Step 2: Extract a couple frames for metadata (vision models skipped in fast mode)
        try:
            max_frames = 2 if fast_mode else 3
            if (not fast_mode) and duration_seconds and duration_seconds > 0:
                max_frames = min(6, max(3, int(duration_seconds // 15)))
        except Exception:
            max_frames = 2 if fast_mode else 3

        logger.info("Using max_frames=%s for extraction (fast_mode=%s)", max_frames, fast_mode)
        all_frames = extract_frames(video_path, frame_dir, max_frames=max_frames)
        logger.info("Frames extracted: %s", [str(p.name) for p in all_frames])
        selected_frames = select_key_frames(all_frames, max_frames=min(2 if fast_mode else 3, len(all_frames) or 1))
        logger.info("Frames selected: %s", [str(p.name) for p in selected_frames])

        if not selected_frames:
            logger.warning("No frames were selected for video analysis.")

        # Step 3: Aggregate video insights (visual + audio)
        insights = await aggregate_video_insights(
            video_path,
            selected_frames,
            language=language,
            use_diarization=enable_diarization,
            skip_vision=fast_mode,
            skip_ocr=fast_mode,
        )
        
        # Step 4: Optional detailed diarization (explicit only — never double-run by default)
        diarization_result = None
        if enable_diarization and os.getenv("ENABLE_DIARIZATION", "0") == "1":
            try:
                logger.info("Getting detailed diarization results...")
                diarization_result = await transcribe_audio_with_diarization(video_path, language)
                if diarization_result and diarization_result.get("full_text"):
                    logger.info("Diarization results obtained successfully")
                else:
                    logger.warning("Diarization returned empty, will use simple transcript")
                    diarization_result = None
            except Exception as e:
                logger.warning(f"Could not get detailed diarization (using simple transcript instead): {e}")
                diarization_result = None
        
        # Step 5: Generate draft captions (local by default; platform-specific uses batch LLM later)
        result = generate_caption_from_insights(
            insights,
            tone,
            mode,
            existing_caption,
            platform=platform,
            use_llm=use_llm_caption,
        )
        
        # Step 6: Enhance result with comprehensive data
        result["analysis"] = {
            "fileName": upload_file.filename,
            "durationSeconds": duration_seconds,
            "framesExtracted": len(all_frames),
            "framesSelected": len(selected_frames),
            **(result.get("analysis", {}) if isinstance(result.get("analysis"), dict) else {}),
        }
        
        # Step 7: Add diarization data if available
        if diarization_result:
            result["transcription"] = {
                "full_text": diarization_result.get("full_text", ""),
                "language": diarization_result.get("language", language),
                "duration": diarization_result.get("duration", 0),
                "speaker_segments": diarization_result.get("speaker_segments", []),
                "formatted_transcript": diarization_result.get("formatted_transcript", ""),
                "summary": diarization_result.get("summary", {}),
            }
            logger.info("Added detailed transcription with speaker diarization to results")
        else:
            # Fallback: use simple transcript from insights
            result["transcription"] = {
                "full_text": insights.get("transcript", ""),
                "language": language,
                "duration": duration_seconds or 0,
                "speaker_segments": [],
                "formatted_transcript": insights.get("transcript", ""),
                "summary": {
                    "total_speakers": 0,
                    "total_segments": 0,
                    "total_duration": duration_seconds or 0,
                }
            }
        
        logger.info("Analysis result built for %s", upload_file.filename)
        return result
    except Exception as e:
        logger.error(f"❌ Pipeline error: {e}")
        logger.exception(e)
        raise
    finally:
        shutil.rmtree(temp_root, ignore_errors=True)
