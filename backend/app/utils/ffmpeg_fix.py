"""
Ensure a working FFmpeg binary is used.

Anaconda's base Library\\bin\\ffmpeg.exe often breaks on Windows with
DLL entry-point errors (g_libintl_bindtextdomain / gdk_pixbuf). We prefer
the bundled imageio-ffmpeg build and put it first on PATH for Whisper/OpenCV tools.
"""
from __future__ import annotations

import logging
import os
import shutil
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

_RESOLVED: Optional[str] = None


def get_ffmpeg_exe() -> Optional[str]:
    """Return absolute path to a working ffmpeg.exe (cached)."""
    global _RESOLVED
    if _RESOLVED and Path(_RESOLVED).exists():
        return _RESOLVED

    candidates = []

    # 1) Project-local shim (stable name: ffmpeg.exe)
    local_bin = Path(__file__).resolve().parents[2] / "bin" / "ffmpeg.exe"
    candidates.append(local_bin)

    # 2) imageio-ffmpeg bundled binary
    try:
        import imageio_ffmpeg

        candidates.append(Path(imageio_ffmpeg.get_ffmpeg_exe()))
    except Exception as exc:
        logger.info("imageio-ffmpeg not available: %s", exc)

    # 3) Explicit env override
    env_path = os.getenv("FFMPEG_BINARY") or os.getenv("IMAGEIO_FFMPEG_EXE")
    if env_path:
        candidates.append(Path(env_path))

    # 4) PATH lookup — skip known-broken Anaconda base ffmpeg when possible
    which = shutil.which("ffmpeg")
    if which:
        candidates.append(Path(which))

    for candidate in candidates:
        if not candidate or not candidate.exists():
            continue
        # Prefer non-anaconda-base Library\\bin builds
        path_str = str(candidate)
        if _is_broken_anaconda_ffmpeg(path_str):
            logger.warning("Skipping broken Anaconda ffmpeg: %s", path_str)
            continue
        if _ffmpeg_runs(candidate):
            _RESOLVED = str(candidate)
            return _RESOLVED

    # Last resort: still return which() even if we couldn't probe
    if which:
        _RESOLVED = which
        return _RESOLVED
    return None


def ensure_ffmpeg_on_path() -> Optional[str]:
    """
    Copy a working ffmpeg into backend/bin/ffmpeg.exe and prepend that dir to PATH
    so libraries that shell out to `ffmpeg` (Whisper) pick it up.
    """
    global _RESOLVED

    backend_root = Path(__file__).resolve().parents[2]
    shim_dir = backend_root / "bin"
    shim_path = shim_dir / "ffmpeg.exe"
    shim_dir.mkdir(parents=True, exist_ok=True)

    source = None
    try:
        import imageio_ffmpeg

        source = Path(imageio_ffmpeg.get_ffmpeg_exe())
    except Exception:
        source = None

    if source and source.exists():
        try:
            if (not shim_path.exists()) or shim_path.stat().st_size != source.stat().st_size:
                shutil.copy2(source, shim_path)
                logger.info("Installed working ffmpeg shim at %s", shim_path)
        except Exception as exc:
            logger.warning("Could not install ffmpeg shim: %s", exc)

    exe = None
    if shim_path.exists() and _ffmpeg_runs(shim_path):
        exe = str(shim_path)
    else:
        exe = get_ffmpeg_exe()

    if not exe:
        logger.error("No working ffmpeg found — audio transcription may fail")
        return None

    exe_dir = str(Path(exe).parent)
    current_path = os.environ.get("PATH", "")
    # Put our shim first; also drop anaconda base Library\\bin from front if present
    parts = [p for p in current_path.split(os.pathsep) if p]
    parts = [p for p in parts if not _is_anaconda_library_bin(p)]
    os.environ["PATH"] = os.pathsep.join([exe_dir] + parts)
    os.environ["FFMPEG_BINARY"] = exe
    os.environ["IMAGEIO_FFMPEG_EXE"] = exe
    _RESOLVED = exe
    logger.info("Using ffmpeg: %s", exe)
    return exe


def _is_anaconda_library_bin(path: str) -> bool:
    normalized = path.replace("/", "\\").lower()
    return normalized.endswith("anaconda3\\library\\bin") or "\\anaconda3\\library\\bin" in normalized


def _is_broken_anaconda_ffmpeg(path: str) -> bool:
    normalized = path.replace("/", "\\").lower()
    return "\\anaconda3\\library\\bin\\ffmpeg" in normalized


def _ffmpeg_runs(path: Path) -> bool:
    try:
        import subprocess

        result = subprocess.run(
            [str(path), "-version"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        return result.returncode == 0 and "ffmpeg version" in (result.stdout or "").lower()
    except Exception:
        return False
