from pathlib import Path
from typing import List, Dict, Any
import logging
import os
import asyncio

logger = logging.getLogger(__name__)

# Cache Whisper model so we don't reload it on every request
_WHISPER_KIND = None
_WHISPER_MODULE = None
_WHISPER_MODEL = None


def _whisper_model_size() -> str:
       size = (os.getenv("WHISPER_MODEL_SIZE") or os.getenv("WHISPER_MODEL") or "base").strip().lower()
       allowed = {"tiny", "base", "small", "medium", "large", "large-v2", "large-v3"}
       return size if size in allowed else "base"


def _load_whisper():
       global _WHISPER_KIND, _WHISPER_MODULE
       if _WHISPER_KIND is not None:
              return (_WHISPER_KIND, _WHISPER_MODULE)

       try:
              import whisper
              logger.info("Whisper library loaded successfully")
              _WHISPER_KIND, _WHISPER_MODULE = ("whisper", whisper)
              return (_WHISPER_KIND, _WHISPER_MODULE)
       except Exception as exc:
              logger.info("Whisper not available: %s", exc)

       # try faster-whisper as fallback
       try:
              from faster_whisper import WhisperModel
              logger.info("faster-whisper available")
              _WHISPER_KIND, _WHISPER_MODULE = ("faster_whisper", WhisperModel)
              return (_WHISPER_KIND, _WHISPER_MODULE)
       except Exception as exc:
              logger.info("faster-whisper not available: %s", exc)
              _WHISPER_KIND, _WHISPER_MODULE = (None, None)
              return (_WHISPER_KIND, _WHISPER_MODULE)


def _get_cached_whisper_model():
       """Load Whisper once and reuse across requests."""
       global _WHISPER_MODEL
       kind, module = _load_whisper()
       if not kind:
              return None, None
       if _WHISPER_MODEL is not None:
              return kind, _WHISPER_MODEL

       size = _whisper_model_size()
       if kind == "whisper":
              logger.info("Loading Whisper model (%s) once for reuse", size)
              _WHISPER_MODEL = module.load_model(size)
       else:
              logger.info("Loading faster-whisper model (%s) once for reuse", size)
              _WHISPER_MODEL = module(size)
       return kind, _WHISPER_MODEL


async def transcribe_audio_from_video(video_path: Path, language: str = "en", use_diarization: bool = True) -> str:
       """
       Transcribe audio from video with optional speaker diarization
       
       Args:
              video_path: Path to video file
              language: Language code for transcription
              use_diarization: Enable advanced speaker diarization (default: True)
       
       Returns:
              Transcribed text (simple string for backward compatibility)
       """
       # Mock mode for testing without heavy deps
       if os.getenv("MOCK_TRANSCRIPT", "0") == "1":
              logger.info("MOCK_TRANSCRIPT enabled; returning synthetic transcript")
              return f"Audio from {video_path.name}: (mock transcript)"

       # Use advanced diarization service if enabled (disabled by default to avoid version conflicts)
       if use_diarization and os.getenv("ENABLE_DIARIZATION", "0") == "1":
              try:
                     from .diarization_service import get_diarization_service
                     logger.info("Using advanced diarization service for transcription")
                     
                     service = get_diarization_service()
                     result = await service.process_video_audio(video_path, language)
                     
                     if result and result.get("full_text"):
                            logger.info("Diarization transcription completed, %d characters", len(result["full_text"]))
                            return result["full_text"]
                     else:
                            logger.warning("Diarization returned empty result, falling back to simple transcription")
              except Exception as exc:
                     logger.warning("Diarization failed (this is normal if pyannote.audio not properly installed), using simple transcription: %s", exc)

       # Fallback to simple transcription (cached model)
       kind, model = _get_cached_whisper_model()
       if not kind or model is None:
              logger.warning(
                     "No ASR backend available; skipping transcription. "
                     "Install whisper or faster-whisper to enable transcription: "
                     "pip install -U openai-whisper faster-whisper"
              )
              return ""

       try:
              if kind == "whisper":
                     logger.info("Starting transcription for %s", video_path)
                     result = model.transcribe(str(video_path), language=language, fp16=False)
                     text = result.get("text", "").strip()
                     logger.info("Transcription completed, %d characters", len(text))
                     return text

              if kind == "faster_whisper":
                     segments, info = model.transcribe(str(video_path), beam_size=1, language=language)
                     text = " ".join([seg.text for seg in segments]).strip()
                     logger.info("Faster-whisper transcription completed, %d characters", len(text))
                     return text

       except Exception as exc:
              logger.exception("ASR transcription failed: %s", exc)
              return ""


async def transcribe_audio_with_diarization(video_path: Path, language: str = "en") -> Dict[str, Any]:
       """
       Transcribe audio with full diarization results
       
       Args:
              video_path: Path to video file
              language: Language code for transcription
       
       Returns:
              Dictionary with detailed diarization results including speaker segments
       """
       try:
              from .diarization_service import get_diarization_service
              
              service = get_diarization_service()
              result = await service.process_video_audio(video_path, language)
              
              logger.info("Diarization completed successfully")
              return result
       except Exception as exc:
              logger.exception("Diarization with full results failed: %s", exc)
              return {
                     "full_text": "",
                     "language": language,
                     "duration": 0,
                     "speaker_segments": [],
                     "formatted_transcript": "",
                     "summary": {
                            "total_speakers": 0,
                            "total_segments": 0,
                            "total_duration": 0,
                     }
              }


def extract_audio_summary(transcript: str) -> str:
       if not transcript:
              return ""
       return transcript.replace("\n", " ").strip()
