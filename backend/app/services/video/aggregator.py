from pathlib import Path
from typing import Dict, List, Optional

from .vision_service import analyze_frames
from .ocr_service import extract_text_from_frames
from .transcript_service import transcribe_audio_from_video
import logging

logger = logging.getLogger(__name__)


async def aggregate_video_insights(
    video_path: Path,
    frames: List[Path],
    language: str = "en",
    use_diarization: bool = False,
    skip_vision: bool = True,
    skip_ocr: bool = True,
) -> Dict[str, object]:
    """
    Aggregate video insights.

    Fast mode (default): transcript only — skips BLIP/EasyOCR model loads that
    can hang analysis for minutes on first run.
    """
    descriptions: List[Dict[str, object]] = []
    on_screen_text: List[str] = []

    if skip_vision:
        logger.info("⚡ Fast mode: skipping BLIP vision analysis")
        descriptions = [
            {
                "frame": frame.name,
                "description": f"Key video frame ({frame.name})",
                "objects": [],
            }
            for frame in (frames or [])
        ]
    else:
        descriptions = analyze_frames(frames)

    if skip_ocr:
        logger.info("⚡ Fast mode: skipping OCR")
    else:
        on_screen_text = extract_text_from_frames(frames)

    logger.info("Starting audio transcription for %s", video_path)
    transcript = await transcribe_audio_from_video(
        video_path,
        language=language,
        use_diarization=use_diarization,
    )
    if transcript:
        logger.info("Transcription produced %d characters", len(transcript))
    else:
        logger.info("Transcription returned empty string")

    return {
        "descriptions": descriptions,
        "on_screen_text": on_screen_text,
        "transcript": transcript,
        "audio_summary": transcript,
        "tagged_objects": _build_tagged_objects(descriptions),
    }


def _build_tagged_objects(descriptions: List[Dict[str, object]]) -> List[str]:
    all_objects = []
    for frame in descriptions:
        if isinstance(frame.get("objects"), list):
            all_objects.extend(frame.get("objects", []))
    unique = []
    for item in all_objects:
        if item not in unique:
            unique.append(item)
    return unique
