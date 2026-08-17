from pathlib import Path
from typing import List


def select_key_frames(frames: List[Path], max_frames: int = 3) -> List[Path]:
    if not frames:
        return []

    ordered_frames = sorted(frames)
    if len(ordered_frames) <= max_frames:
        return ordered_frames

    indexes = [0, len(ordered_frames) // 2, len(ordered_frames) - 1]
    selected = [ordered_frames[i] for i in sorted(set(indexes))]
    return selected[:max_frames]
