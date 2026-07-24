"""
Advanced Speaker Diarization Service
Integrates Whisper transcription with speaker identification for video analysis
"""
import os
import sys
import logging
import traceback
import wave
import contextlib
import subprocess
import tempfile
import numpy as np
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime as dt, timedelta

logger = logging.getLogger(__name__)

# Core ML imports with availability checks
try:
    import whisper
    import torch
    import torchaudio
    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False
    logger.warning("Whisper and PyTorch not available - diarization will be disabled")

try:
    import pyannote.audio
    from pyannote.audio.pipelines.speaker_verification import PretrainedSpeakerEmbedding
    from pyannote.audio import Audio
    from pyannote.core import Segment
    PYANNOTE_AVAILABLE = True
except (ImportError, AttributeError) as e:
    PYANNOTE_AVAILABLE = False
    logger.warning(f"PyAnnote.audio not available - speaker embeddings disabled: {e}")

try:
    from sklearn.cluster import AgglomerativeClustering
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    logger.warning("scikit-learn not available - speaker clustering disabled")


class DiarizationService:
    """
    Production-ready Speaker Diarization Service for video content analysis
    Provides transcription with speaker identification and Q&A detection
    """
    
    def __init__(self):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu") if WHISPER_AVAILABLE else None
        self.whisper_model = None
        self.embedding_model = None
        self.audio_processor = None
        self.initialized = False
        
        # Configuration from .env
        whisper_model_size = os.getenv("WHISPER_MODEL_SIZE")
        if not whisper_model_size:
            logger.warning("⚠️  WHISPER_MODEL_SIZE not set in .env, using 'base'")
            whisper_model_size = "base"
            
        self.config = {
            "whisper_model_size": whisper_model_size,
            "language": "en",
            "num_speakers": 2,  # Default for interviews/dialogues
            "sample_rate": 16000,
            "min_segment_duration": 0.5,
            "max_segment_duration": 30.0,
            "embedding_dimension": 192,
            "clustering_method": "agglomerative",
            "chunk_length": 30,
        }
        
        logger.info(f"[DIARIZATION] Service initialized - Device: {self.device}, Model: {self.config['whisper_model_size']}")
    
    async def initialize_models(self):
        """Initialize all required models for diarization"""
        if self.initialized or not WHISPER_AVAILABLE:
            return
        
        try:
            logger.info(f"[DIARIZATION] Loading Whisper {self.config['whisper_model_size']} model...")
            self.whisper_model = whisper.load_model(self.config["whisper_model_size"])
            logger.info(f"✅ Whisper {self.config['whisper_model_size']} model loaded")
            
            # Load speaker embedding model with fallback
            if PYANNOTE_AVAILABLE:
                try:
                    logger.info("[DIARIZATION] Loading speaker embedding model...")
                    self.embedding_model = PretrainedSpeakerEmbedding(
                        "speechbrain/spkrec-ecapa-voxceleb",
                        device=self.device
                    )
                    logger.info("✅ Speaker embedding model loaded")
                except Exception as e:
                    logger.warning(f"⚠️ Speaker embedding model failed to load: {e}")
                    self.embedding_model = None
                
                # Initialize audio processor
                self.audio_processor = Audio()
                logger.info("✅ Audio processor initialized")
            
            self.initialized = True
            logger.info("🚀 [DIARIZATION] Models initialized successfully!")
            
        except Exception as e:
            logger.error(f"❌ [DIARIZATION] Model initialization failed: {e}")
            logger.error(traceback.format_exc())
            raise
    
    async def process_video_audio(
        self,
        video_path: Path,
        language: str = "en"
    ) -> Dict[str, Any]:
        """
        Process video audio with advanced diarization
        
        Args:
            video_path: Path to video file
            language: Language code for transcription
            
        Returns:
            Comprehensive diarization results with transcription and speaker analysis
        """
        try:
            await self.initialize_models()
            
            if not WHISPER_AVAILABLE:
                logger.warning("Whisper not available - returning empty transcription")
                return self._empty_result()
            
            logger.info(f"🎵 [DIARIZATION] Processing audio from: {video_path}")
            
            # Step 1: Extract audio if needed (video file)
            audio_path = await self._extract_audio_from_video(video_path)
            
            # Step 2: Transcribe with Whisper
            transcription_result = await self._transcribe_audio(audio_path, language)
            
            # Step 3: Extract speaker embeddings (if available)
            if self.embedding_model and SKLEARN_AVAILABLE:
                speaker_embeddings = await self._extract_speaker_embeddings(
                    audio_path, transcription_result["segments"]
                )
                
                # Step 4: Cluster speakers
                speaker_assignments = await self._cluster_speakers(
                    speaker_embeddings, transcription_result["segments"]
                )
            else:
                # Fallback: single speaker
                speaker_assignments = self._create_single_speaker_assignments(
                    transcription_result["segments"]
                )
            
            # Step 5: Generate enhanced transcript
            enhanced_transcript = await self._generate_enhanced_transcript(
                transcription_result, speaker_assignments
            )
            
            # Step 6: Cleanup temporary files
            if audio_path != str(video_path):
                await self._cleanup_temp_files(audio_path)
            
            logger.info(f"✅ [DIARIZATION] Processing completed")
            return enhanced_transcript
            
        except Exception as e:
            logger.error(f"❌ [DIARIZATION] Processing failed: {e}")
            logger.error(traceback.format_exc())
            return self._empty_result()
    
    async def _extract_audio_from_video(self, video_path: Path) -> str:
        """Extract audio from video file or return path if already audio"""
        try:
            # Check if file is already audio format
            audio_extensions = {'.mp3', '.wav', '.m4a', '.aac', '.ogg', '.flac'}
            if video_path.suffix.lower() in audio_extensions:
                return str(video_path)
            
            # Create temp directory
            temp_dir = Path(tempfile.gettempdir()) / "diarization"
            temp_dir.mkdir(parents=True, exist_ok=True)
            
            # Extract audio using ffmpeg if available
            output_path = temp_dir / f"audio_{video_path.stem}_{int(dt.now().timestamp())}.wav"
            
            try:
                subprocess.run([
                    'ffmpeg', '-i', str(video_path),
                    '-ar', str(self.config["sample_rate"]),
                    '-ac', '1',  # Mono
                    '-f', 'wav',
                    str(output_path), '-y'
                ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
                
                logger.info(f"🎧 [AUDIO_EXTRACT] Extracted audio to: {output_path}")
                return str(output_path)
            except (FileNotFoundError, subprocess.CalledProcessError) as e:
                logger.warning(f"⚠️ [AUDIO_EXTRACT] FFmpeg extraction failed: {e}")
                # Return original path and let Whisper handle it
                return str(video_path)
                
        except Exception as e:
            logger.error(f"❌ [AUDIO_EXTRACT] Failed: {e}")
            return str(video_path)
    
    async def _transcribe_audio(self, audio_path: str, language: str) -> Dict[str, Any]:
        """Transcribe audio using Whisper"""
        try:
            logger.info(f"🎤 [WHISPER] Starting transcription...")
            
            # Transcribe
            result = self.whisper_model.transcribe(
                audio_path,
                language=language if language != 'auto' else None,
                task="transcribe",
                verbose=False
            )
            
            # Get audio duration for validation
            try:
                with contextlib.closing(wave.open(audio_path, 'r')) as f:
                    frames = f.getnframes()
                    rate = f.getframerate()
                    duration = frames / float(rate)
            except Exception:
                # Fallback duration from segments
                duration = result["segments"][-1]["end"] if result["segments"] else 0
            
            # Process segments with timestamp correction
            processed_segments = []
            for segment in result["segments"]:
                processed_segments.append({
                    "id": segment["id"],
                    "start": segment["start"],
                    "end": min(duration, segment["end"]),
                    "text": segment["text"].strip(),
                    "confidence": segment.get("avg_logprob", 0.0),
                })
            
            logger.info(f"✅ [WHISPER] Transcription completed: {len(processed_segments)} segments")
            
            return {
                "text": result["text"],
                "language": result.get("language", language),
                "segments": processed_segments,
                "duration": duration
            }
            
        except Exception as e:
            logger.error(f"❌ [WHISPER] Transcription failed: {e}")
            return {
                "text": "",
                "language": language,
                "segments": [],
                "duration": 0
            }
    
    async def _extract_speaker_embeddings(
        self, 
        audio_path: str, 
        segments: List[Dict]
    ) -> np.ndarray:
        """Extract speaker embeddings for each segment"""
        try:
            logger.info(f"🧠 [EMBEDDINGS] Extracting for {len(segments)} segments...")
            
            embeddings = []
            for i, segment in enumerate(segments):
                try:
                    start = segment["start"]
                    end = segment["end"]
                    
                    # Skip very short segments
                    if end - start < 0.5:
                        embeddings.append(np.zeros(self.config["embedding_dimension"]))
                        continue
                    
                    # Load audio segment
                    waveform, sample_rate = torchaudio.load(
                        audio_path,
                        frame_offset=int(start * 16000),
                        num_frames=int((end - start) * 16000)
                    )
                    
                    # Ensure minimum length
                    if waveform.size(1) < 1600:
                        embeddings.append(np.zeros(self.config["embedding_dimension"]))
                        continue
                    
                    # Resample if necessary
                    if sample_rate != 16000:
                        import torchaudio.transforms as T
                        resampler = T.Resample(sample_rate, 16000)
                        waveform = resampler(waveform)
                    
                    # Generate embedding
                    with torch.no_grad():
                        if waveform.dim() == 1:
                            waveform = waveform.unsqueeze(0)
                        
                        embedding = self.embedding_model.encode_batch(waveform.unsqueeze(0))
                        
                        if embedding.dim() > 1:
                            embedding = embedding.squeeze()
                    
                    embedding_np = embedding.cpu().numpy()
                    if embedding_np.ndim > 1:
                        embedding_np = embedding_np.flatten()
                    
                    embeddings.append(embedding_np)
                    
                except Exception as e:
                    logger.debug(f"⚠️ [EMBEDDINGS] Failed for segment {i}: {e}")
                    embeddings.append(np.zeros(self.config["embedding_dimension"]))
            
            embeddings_array = np.array(embeddings)
            embeddings_array = np.nan_to_num(embeddings_array)
            
            logger.info(f"✅ [EMBEDDINGS] Extracted {len(embeddings)} embeddings")
            return embeddings_array
            
        except Exception as e:
            logger.error(f"❌ [EMBEDDINGS] Extraction failed: {e}")
            return np.zeros((len(segments), self.config["embedding_dimension"]))
    
    async def _cluster_speakers(
        self, 
        embeddings: np.ndarray, 
        segments: List[Dict]
    ) -> List[Dict]:
        """Cluster speakers using Agglomerative Clustering"""
        try:
            logger.info(f"🔗 [CLUSTERING] Starting speaker clustering...")
            
            if len(embeddings) < 2:
                return [{"segment_id": 0, "speaker_id": "SPEAKER_1", "confidence": 1.0}]
            
            # Cluster speakers
            clustering = AgglomerativeClustering(
                n_clusters=min(self.config["num_speakers"], len(embeddings)),
                linkage='ward'
            )
            
            labels = clustering.fit_predict(embeddings)
            
            # Create speaker assignments
            speaker_assignments = []
            for i, (segment, label) in enumerate(zip(segments, labels)):
                speaker_id = f"SPEAKER_{label + 1}"
                
                speaker_assignments.append({
                    "segment_id": i,
                    "speaker_id": speaker_id,
                    "confidence": 0.85,
                    "start": segment["start"],
                    "end": segment["end"],
                    "text": segment["text"]
                })
            
            unique_speakers = len(set(labels))
            logger.info(f"✅ [CLUSTERING] Identified {unique_speakers} speakers")
            
            return speaker_assignments
            
        except Exception as e:
            logger.error(f"❌ [CLUSTERING] Failed: {e}")
            return self._create_single_speaker_assignments(segments)
    
    def _create_single_speaker_assignments(self, segments: List[Dict]) -> List[Dict]:
        """Fallback: assign all segments to single speaker"""
        return [
            {
                "segment_id": i,
                "speaker_id": "SPEAKER_1",
                "confidence": 1.0,
                "start": seg["start"],
                "end": seg["end"],
                "text": seg["text"]
            }
            for i, seg in enumerate(segments)
        ]
    
    async def _generate_enhanced_transcript(
        self,
        transcription_result: Dict[str, Any],
        speaker_assignments: List[Dict]
    ) -> Dict[str, Any]:
        """Generate enhanced transcript with speaker labels"""
        try:
            logger.info(f"📝 [TRANSCRIPT] Generating enhanced transcript...")
            
            # Merge consecutive segments from same speaker
            enhanced_segments = []
            current_speaker = None
            current_text_parts = []
            current_start = None
            current_end = None
            
            for assignment in speaker_assignments:
                if current_speaker is None:
                    current_speaker = assignment["speaker_id"]
                    current_text_parts = [assignment["text"]]
                    current_start = assignment["start"]
                    current_end = assignment["end"]
                elif current_speaker == assignment["speaker_id"]:
                    current_text_parts.append(assignment["text"])
                    current_end = assignment["end"]
                else:
                    enhanced_segments.append({
                        "speaker": current_speaker,
                        "start": current_start,
                        "end": current_end,
                        "text": " ".join(current_text_parts).strip(),
                        "duration": current_end - current_start
                    })
                    
                    current_speaker = assignment["speaker_id"]
                    current_text_parts = [assignment["text"]]
                    current_start = assignment["start"]
                    current_end = assignment["end"]
            
            # Add final segment
            if current_speaker and current_text_parts:
                enhanced_segments.append({
                    "speaker": current_speaker,
                    "start": current_start,
                    "end": current_end,
                    "text": " ".join(current_text_parts).strip(),
                    "duration": current_end - current_start
                })
            
            # Generate formatted transcript
            formatted_transcript = []
            for segment in enhanced_segments:
                time_str = str(timedelta(seconds=round(segment["start"])))
                formatted_transcript.append(
                    f"\n[{segment['speaker']}] ({time_str})\n{segment['text']}"
                )
            
            logger.info(f"✅ [TRANSCRIPT] Enhanced transcript generated")
            
            return {
                "full_text": transcription_result["text"],
                "language": transcription_result["language"],
                "duration": transcription_result["duration"],
                "speaker_segments": enhanced_segments,
                "formatted_transcript": "\n".join(formatted_transcript),
                "summary": {
                    "total_speakers": len(set(seg["speaker"] for seg in enhanced_segments)),
                    "total_segments": len(enhanced_segments),
                    "total_duration": transcription_result["duration"],
                }
            }
            
        except Exception as e:
            logger.error(f"❌ [TRANSCRIPT] Generation failed: {e}")
            return self._empty_result()
    
    async def _cleanup_temp_files(self, file_path: str):
        """Clean up temporary files"""
        try:
            if file_path and Path(file_path).exists():
                Path(file_path).unlink()
                logger.info(f"🧹 Cleaned up: {file_path}")
        except Exception as e:
            logger.warning(f"⚠️ Cleanup failed: {e}")
    
    def _empty_result(self) -> Dict[str, Any]:
        """Return empty result structure"""
        return {
            "full_text": "",
            "language": "en",
            "duration": 0,
            "speaker_segments": [],
            "formatted_transcript": "",
            "summary": {
                "total_speakers": 0,
                "total_segments": 0,
                "total_duration": 0,
            }
        }


# Singleton instance
_diarization_service = None

def get_diarization_service() -> DiarizationService:
    """Get or create diarization service singleton"""
    global _diarization_service
    if _diarization_service is None:
        _diarization_service = DiarizationService()
    return _diarization_service
