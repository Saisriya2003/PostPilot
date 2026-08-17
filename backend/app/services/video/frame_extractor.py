import shutil
import subprocess
from pathlib import Path
from typing import List, Optional
from fastapi import UploadFile

try:
    import cv2
except ImportError:
    cv2 = None
import logging

logger = logging.getLogger(__name__)


def _find_ffmpeg() -> Optional[str]:
    try:
        from app.utils.ffmpeg_fix import get_ffmpeg_exe

        resolved = get_ffmpeg_exe()
        if resolved:
            return resolved
    except Exception:
        pass
    return shutil.which("ffmpeg")


def save_upload_to_temp(upload_file: UploadFile, target_path: Path) -> Path:
    target_path.parent.mkdir(parents=True, exist_ok=True)
    upload_file.file.seek(0)
    with target_path.open("wb") as out_file:
        shutil.copyfileobj(upload_file.file, out_file)
    upload_file.file.seek(0)
    logger.info("Saved upload to %s", target_path)
    return target_path


def get_video_duration(video_path: Path) -> Optional[float]:
    if cv2 is not None:
        capture = cv2.VideoCapture(str(video_path))
        if capture.isOpened():
            duration = capture.get(cv2.CAP_PROP_POS_MSEC) / 1000.0 if capture.get(cv2.CAP_PROP_POS_MSEC) else None
            if not duration:
                frame_count = capture.get(cv2.CAP_PROP_FRAME_COUNT)
                fps = capture.get(cv2.CAP_PROP_FPS)
                duration = float(frame_count / fps) if frame_count and fps else None
            capture.release()
            logger.info("Video duration (cv2) for %s: %s", video_path, duration)
            return duration
    ffmpeg_path = _find_ffmpeg()
    if ffmpeg_path:
        command = [
            ffmpeg_path,
            "-i",
            str(video_path),
            "-hide_banner",
            "-loglevel",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
        ]
        result = subprocess.run(command, capture_output=True, text=True)
        if result.returncode == 0:
            try:
                return float(result.stdout.strip())
            except ValueError:
                return None
    return None


def extract_frames(video_path: Path, output_dir: Path, max_frames: int = 5) -> List[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    frames = []
    if cv2 is not None:
        frames = _extract_frames_with_opencv(video_path, output_dir, max_frames)
    else:
        ffmpeg_path = _find_ffmpeg()
        if ffmpeg_path:
            frames = _extract_frames_with_ffmpeg(ffmpeg_path, video_path, output_dir, max_frames)

    if not frames:
        # fallback: use the first frame only if the video can be loaded
        if cv2 is not None:
            frames = _extract_frames_with_opencv(video_path, output_dir, 1)
    logger.info("extract_frames produced %d frames for %s", len(frames), video_path)
    return frames
def _extract_frames_with_opencv(video_path: Path, output_dir: Path, max_frames: int) -> List[Path]:
    capture = cv2.VideoCapture(str(video_path))
    if not capture.isOpened():
        logger.error("OpenCV failed to open video: %s", video_path)
        return []

    frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    if frame_count <= 0:
        capture.release()
        return []

    step = max(1, frame_count // max_frames)
    frame_paths: List[Path] = []
    saved = 0
    frame_index = 0

    while saved < max_frames and capture.isOpened():
        capture.set(cv2.CAP_PROP_POS_FRAMES, frame_index)
        success, frame = capture.read()
        if not success:
            break
        output_path = output_dir / f"frame_{saved + 1:02d}.jpg"
        cv2.imwrite(str(output_path), frame)
        frame_paths.append(output_path)
        saved += 1
        frame_index += step

    capture.release()
    return frame_paths


def _extract_frames_with_ffmpeg(ffmpeg_path: str, video_path: Path, output_dir: Path, max_frames: int) -> List[Path]:
    output_pattern = str(output_dir / "frame_%02d.jpg")
    command = [
        ffmpeg_path,
        "-y",
        "-i",
        str(video_path),
        "-vf",
        f"fps=1",
        "-frames:v",
        str(max_frames),
        "-q:v",
        "2",
        output_pattern,
    ]
    try:
        subprocess.run(command, capture_output=True, text=True, check=True)
    except subprocess.CalledProcessError as exc:
        logger.exception("ffmpeg frame extraction failed: %s", exc)
    frames = sorted(output_dir.glob("frame_*.jpg"))
    logger.info("ffmpeg extracted %d frames", len(frames))
    return frames
