import os
from typing import Any, Dict, Optional

from app.repositories.in_memory import InMemoryRepo

repo = InMemoryRepo()

caption_templates = {
    "Professional": [
        "A polished update that feels clear, thoughtful, and worth sharing.",
        "A simple moment that carries a strong message and feels natural to post.",
        "A refined takeaway that feels intentional and easy to connect with.",
    ],
    "Casual": [
        "A little moment that felt too good not to share.",
        "Something simple, genuine, and easy to talk about.",
        "A natural moment that feels real and worth posting.",
    ],
    "Excited": [
        "This one had to be shared.",
        "A moment that feels exciting and impossible to keep to yourself.",
        "This felt energetic, fresh, and worth putting out there.",
    ],
    "Informative": [
        "A quick update with the details that matter most.",
        "A clear take on something worth highlighting.",
        "A concise moment that feels useful and easy to understand.",
    ],
    "Inspirational": [
        "A small moment with a bigger feeling behind it.",
        "A simple scene that carries real meaning.",
        "A reminder that the best stories are often the simplest.",
    ],
}


def create_post(data: dict):
    return repo.create("posts", data)


def list_posts():
    return repo.list("posts")


def generate_caption_suggestions(media_type: str = "video", tone: str = "Professional", mode: str = "generate", existing_caption: Optional[str] = None) -> Dict[str, Any]:
    is_video = media_type.lower() in {"video", "reel", "short", "mp4", "mov"}
    tone_key = tone.capitalize() if tone else "Professional"
    templates = caption_templates.get(tone_key, caption_templates["Professional"])
    base = templates[0] if not templates else templates[0]

    if mode == "rewrite" and existing_caption:
        caption = f"A fresh take on the same moment: {existing_caption.strip()}"
    else:
        caption = f"{base}\n\n{'It feels especially natural in motion, which is why it works so well on video.' if is_video else 'It feels clean, simple, and easy to connect with.'}"

    hashtags = ["#ContentCreation", "#SocialMedia", "#Storytelling"]
    if is_video:
        hashtags.extend(["#Reels", "#VideoContent", "#ShortFormVideo"])
    else:
        hashtags.extend(["#VisualStory", "#CreativeContent"])

    if tone_key == "Excited":
        hashtags.append("#MustWatch")
    elif tone_key == "Inspirational":
        hashtags.append("#Inspiration")
    elif tone_key == "Informative":
        hashtags.append("#Insights")

    cta = "Watch it till the end and see what stands out to you." if is_video else "Take a closer look and see the full story for yourself."

    return {
        "caption": caption,
        "hashtags": hashtags[:6],
        "cta": cta,
    }


def generate_video_analysis(file_name: str, media_type: str = "video", tone: str = "Professional", mode: str = "generate", existing_caption: Optional[str] = None, size_bytes: int = 0, duration_seconds: Optional[int] = None) -> Dict[str, Any]:
    name = (file_name or "").lower()
    is_video = media_type.lower() in {"video", "reel", "short", "mp4", "mov"}
    tone_key = tone.capitalize() if tone else "Professional"
    has_music = any(keyword in name for keyword in ["music", "song", "beat", "audio"])
    has_subtitles = any(keyword in name for keyword in ["sub", "subtitle", "caption", "text", "title"])
    has_trend = any(keyword in name for keyword in ["trend", "reel", "short", "clip", "viral"])
    is_long = bool(duration_seconds and duration_seconds > 25)

    if mode == "rewrite" and existing_caption:
        caption = f"A fresh take on the same moment: {existing_caption.strip()}"
    else:
        if has_music:
            caption = "A music-led moment that feels energetic, memorable, and made for the scroll."
        elif has_subtitles:
            caption = "A story-driven moment with clear on-screen text that makes the message feel instantly understandable."
        elif has_trend:
            caption = "A fast-paced, trend-friendly moment that feels timely, engaging, and easy to share."
        elif is_long:
            caption = "A fuller story that unfolds naturally over time and feels worth watching through."
        else:
            caption = "A polished, natural video moment that feels authentic, easy to watch, and worth sharing."

    title = f"{tone_key} video highlight" if is_video else f"{tone_key} visual highlight"
    if has_music:
        title = "Music-driven video highlight"
    elif has_subtitles:
        title = "Story-driven video highlight"
    elif has_trend:
        title = "Trend-ready video highlight"

    hashtags = ["#ContentCreation", "#SocialMedia", "#Storytelling"]
    if is_video:
        hashtags.extend(["#Reels", "#VideoContent", "#ShortFormVideo"])
    if has_music:
        hashtags.append("#SoundOn")
    if has_subtitles:
        hashtags.append("#CaptionedVideo")
    if has_trend:
        hashtags.append("#TrendAlert")
    if tone_key == "Excited":
        hashtags.append("#MustWatch")
    elif tone_key == "Inspirational":
        hashtags.append("#Inspiration")
    elif tone_key == "Informative":
        hashtags.append("#Insights")

    cta = "Watch it till the end and see the story unfold." if is_video else "Take a closer look and see the full story for yourself."
    emoji_suggestions = ["🎥", "✨", "💡"]
    if has_music:
        emoji_suggestions = ["🎵", "🎥", "✨"]
    if has_subtitles:
        emoji_suggestions = ["📝", "🎥", "✨"]

    return {
        "caption": caption,
        "hashtags": hashtags[:8],
        "title": title,
        "cta": cta,
        "emojiSuggestions": emoji_suggestions,
        "analysis": {
            "hasMusic": has_music,
            "hasSubtitles": has_subtitles,
            "hasTrend": has_trend,
            "isLong": is_long,
            "sizeBytes": size_bytes,
            "durationSeconds": duration_seconds,
        },
    }
