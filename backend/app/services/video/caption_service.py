import json
import os
from pathlib import Path
from typing import Dict, List

import requests
from dotenv import load_dotenv

load_dotenv()

import logging

logger = logging.getLogger(__name__)
import re
from collections import Counter

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL")
GEMINI_API_URL = os.getenv("GEMINI_API_URL")

# Validation: Ensure critical env vars are set
if not GEMINI_MODEL:
    logger.error("❌ GEMINI_MODEL not set in .env file!")
    GEMINI_MODEL = "gemini-1.5-flash"  # Emergency fallback only

if not GEMINI_API_URL:
    logger.error("❌ GEMINI_API_URL not set in .env file!")
    GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1beta/models"  # Emergency fallback only


def _mask_key(k: str | None) -> str:
    if not k:
        return "(none)"
    s = str(k)
    if len(s) <= 8:
        return "****" + s[-4:]
    return s[:4] + "..." + s[-4:]


logger.info("Gemini model configured: %s", GEMINI_MODEL)
if GEMINI_API_KEY:
    logger.info("GEMINI_API_KEY is set (masked=%s)", _mask_key(GEMINI_API_KEY))
else:
    logger.info("GEMINI_API_KEY not set. Using local caption generation (this is fine).")

# Optional debug: reveal full key only when explicitly enabled (dangerous).
if os.getenv("SHOW_UNMASKED_KEYS") == "1":
    if GEMINI_API_KEY:
        logger.warning("SHOW_UNMASKED_KEYS is set — printing full GEMINI_API_KEY (insecure): %s", GEMINI_API_KEY)
    else:
        try:
            # if a query key was present but env key not set, try to find it in the original .env URL
            pass
        except Exception:
            pass


# Note: GEMINI_API_URL is intentionally not read from the environment.
# The request URL is constructed locally in `_call_gemini` using `GEMINI_MODEL`.


PLATFORM_COPY_RULES = {
    "instagram": {
        "style": "Reel-ready, conversational, line breaks, light emojis OK",
        "caption_limit": 2200,
        "hashtag_count": "8-12",
        "hashtag_limit": 12,
    },
    "youtube": {
        "style": "Clear title-friendly description, SEO keywords, value-first",
        "caption_limit": 4000,
        "hashtag_count": "5-8",
        "hashtag_limit": 8,
    },
    "facebook": {
        "style": "Friendly shareable post, natural sentences, light CTA",
        "caption_limit": 2000,
        "hashtag_count": "3-6",
        "hashtag_limit": 6,
    },
    "linkedin": {
        "style": "Professional insight, short paragraphs, no slang",
        "caption_limit": 1800,
        "hashtag_count": "3-5",
        "hashtag_limit": 5,
    },
    "twitter": {
        "style": "Punchy tweet under 240 chars before hashtags",
        "caption_limit": 240,
        "hashtag_count": "1-3",
        "hashtag_limit": 3,
    },
    "tiktok": {
        "style": "Native TikTok voice, hook in first line, short",
        "caption_limit": 150,
        "hashtag_count": "3-5",
        "hashtag_limit": 5,
    },
    "generic": {
        "style": "Clear and engaging social caption",
        "caption_limit": 500,
        "hashtag_count": "5-8",
        "hashtag_limit": 8,
    },
}


def generate_caption_from_insights(
    insights: Dict[str, object],
    tone: str = "Professional",
    mode: str = "generate",
    existing_caption: str | None = None,
    platform: str = "generic",
    use_llm: bool = True,
) -> Dict[str, object]:
    logger.info(
        "=" * 70
    )
    logger.info("🎬 CAPTION GENERATION STARTED")
    logger.info("=" * 70)
    logger.info(
        "Settings - Tone: %s, Mode: %s, Platform: %s, use_llm: %s",
        tone,
        mode,
        platform,
        use_llm,
    )
    logger.info(
        "Insights - Descriptions: %d, OCR texts: %d, Transcript: %d chars",
        len(insights.get("descriptions", [])),
        len(insights.get("on_screen_text", [])),
        len(insights.get("transcript", ""))
    )
    
    # Log quality of inputs
    descriptions = insights.get("descriptions", [])
    if descriptions:
        first_desc = descriptions[0].get("description", "")
        if "video frame extracted from" in first_desc.lower():
            logger.error("❌ CRITICAL: Vision service returned FALLBACK descriptions!")
            logger.error("   This means BLIP2 is not working - captions will be poor quality")
        else:
            logger.info("✅ Vision descriptions look good")

    if use_llm:
        prompt = _build_caption_prompt(insights, tone, mode, existing_caption, platform)
        logger.info(f"📝 Prompt built: {len(prompt)} characters")
        response_text = _call_llm(prompt, insights, tone, mode, existing_caption, fast=True)
        if not response_text:
            logger.error("❌ NO RESPONSE from LLM - using fallback caption generator")
        result = _parse_response_text(response_text, insights, tone)
    else:
        # Fast local path used during video analysis (platform captions use batch LLM later)
        result = _parse_response_text(
            _local_caption_json(insights, tone, mode, existing_caption),
            insights,
            tone,
        )

    trending_hashtags = get_platform_trending_hashtags(platform, insights)
    result_hashtags = merge_and_score_hashtags(result.get("hashtags", []), trending_hashtags, platform)
    caption_text = str(result.get("caption", "") or "")
    result_hashtags = refine_hashtags_for_content(result_hashtags, caption_text, insights, platform)
    trending_hashtags = refine_hashtags_for_content(trending_hashtags, caption_text, insights, platform)

    result["trending_hashtags"] = trending_hashtags
    result["hashtags"] = result_hashtags
    result["platform_caption"] = _format_platform_caption(result.get("caption", ""), result_hashtags, platform)

    logger.info("=" * 70)
    logger.info("✅ CAPTION GENERATION COMPLETED")
    logger.info("=" * 70)
    return result


def generate_platform_captions_batch(
    insights: Dict[str, object],
    platforms: List[str],
    tone: str = "Professional",
    hashtag_count: int | None = None,
) -> Dict[str, Dict[str, object]]:
    """
    Generate separate captions + hashtags for each platform in ONE fast Gemini call.
    Avoids re-running Whisper/BLIP/OCR per platform.
    """
    cleaned_platforms = []
    seen = set()
    for platform in platforms or ["generic"]:
        key = (platform or "generic").strip().lower()
        if key and key not in seen:
            seen.add(key)
            cleaned_platforms.append(key)

    if not cleaned_platforms:
        cleaned_platforms = ["generic"]

    logger.info("⚡ Fast multi-platform caption generation for: %s", cleaned_platforms)
    prompt = _build_multi_platform_prompt(insights, cleaned_platforms, tone)
    response_text = _call_llm(prompt, insights, tone, "generate", None, fast=True)

    parsed_platforms: Dict[str, Dict[str, object]] = {}
    if response_text:
        parsed_platforms = _parse_multi_platform_response(response_text, cleaned_platforms)

    # Fill any missing platforms with local + trending hashtags
    output: Dict[str, Dict[str, object]] = {}
    for platform in cleaned_platforms:
        item = parsed_platforms.get(platform) or {}
        caption = str(item.get("caption") or "").strip()
        hashtags = item.get("hashtags") if isinstance(item.get("hashtags"), list) else []

        if not caption:
            local = _local_caption_payload(insights, tone, "generate", None)
            caption = str(local.get("caption") or "").strip()
            hashtags = local.get("hashtags") or []

        # Enforce platform length
        rules = PLATFORM_COPY_RULES.get(platform, PLATFORM_COPY_RULES["generic"])
        limit = int(rules["caption_limit"])
        if len(caption) > limit:
            caption = caption[: max(0, limit - 3)].rstrip() + "..."

        platform_max = _platform_hashtag_limit(platform)
        default_hard = min(platform_max, int(rules["hashtag_limit"]))
        if hashtag_count is not None and int(hashtag_count) > 0:
            hard_limit = min(max(int(hashtag_count), default_hard), platform_max, 30)
        else:
            hard_limit = default_hard

        trending = get_platform_trending_hashtags(platform, insights, limit=hard_limit)
        merged = merge_and_score_hashtags(hashtags, trending, platform, limit=hard_limit)
        merged = refine_hashtags_for_content(merged, caption, insights, platform, limit=hard_limit)
        merged = merged[:hard_limit]

        output[platform] = {
            "caption": caption,
            "hashtags": merged,
            "trending_hashtags": refine_hashtags_for_content(
                trending, caption, insights, platform, limit=hard_limit
            )[:hard_limit],
            "platform_caption": _format_platform_caption(caption, merged, platform),
            "title": str(item.get("title") or "").strip(),
        }

    return output


def _build_multi_platform_prompt(
    insights: Dict[str, object],
    platforms: List[str],
    tone: str,
) -> str:
    transcript = str(insights.get("transcript", "") or "").strip()
    descriptions = insights.get("descriptions", []) or []
    on_screen_text = insights.get("on_screen_text", []) or []
    tagged_objects = insights.get("tagged_objects", []) or []

    description_text = " | ".join(
        [str(frame.get("description", "")).strip() for frame in descriptions if frame.get("description")]
    )
    screen_text = "; ".join([str(item) for item in on_screen_text if item])
    objects_text = ", ".join([str(item) for item in tagged_objects if item])

    short_transcript = transcript[:700] + ("..." if len(transcript) > 700 else "")
    short_desc = description_text[:350] + ("..." if len(description_text) > 350 else "")
    short_screen = screen_text[:220] + ("..." if len(screen_text) > 220 else "")

    platform_specs = []
    for platform in platforms:
        rules = PLATFORM_COPY_RULES.get(platform, PLATFORM_COPY_RULES["generic"])
        platform_specs.append(
            f"- {platform}: style={rules['style']}; max_caption_chars={rules['caption_limit']}; "
            f"hashtags={rules['hashtag_count']}"
        )

    platform_keys = ", ".join([f'"{p}"' for p in platforms])
    return f"""You are an expert social media copywriter.
Write ONE accurate caption and matching hashtags for EACH platform below.
Tone: {tone}

VIDEO CONTEXT:
TRANSCRIPT: {short_transcript or "(none)"}
VISUALS: {short_desc or "(none)"}
ON-SCREEN TEXT: {short_screen or "(none)"}
OBJECTS: {objects_text or "(none)"}

PLATFORM RULES:
{chr(10).join(platform_specs)}

STRICT REQUIREMENTS:
- Caption must match the actual video content (no invented facts)
- Different wording per platform (do not copy-paste the same caption)
- Hashtags must be clear TOPIC tags people would search (product, niche, outcome)
- Prefer compound tags like #salesautomation #leadgeneration #aisales #crm
- Include brand as one tag when named (e.g. #FastSales99)
- NEVER use random single verbs (#close #turning #calling), filler (#video #content #post #trending), or OCR gibberish (#genialx)
- 4-8 high-quality hashtags max
- Return ONLY valid JSON

JSON schema:
{{
  "platforms": {{
    "<platform>": {{
      "caption": "platform-specific caption text without hashtags",
      "hashtags": ["#tag1", "#tag2"],
      "title": "optional short title"
    }}
  }}
}}

Generate keys for exactly these platforms: {platform_keys}
"""


def _parse_multi_platform_response(
    response_text: str,
    platforms: List[str],
) -> Dict[str, Dict[str, object]]:
    cleaned = _clean_json_from_markdown(response_text or "")
    try:
        payload = json.loads(cleaned)
    except Exception:
        # Attempt to extract outermost JSON object
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if not match:
            logger.error("Failed to parse multi-platform caption JSON")
            return {}
        try:
            payload = json.loads(match.group(0))
        except Exception as exc:
            logger.error("Failed to parse multi-platform caption JSON: %s", exc)
            return {}

    platforms_block = payload.get("platforms") if isinstance(payload, dict) else None
    if not isinstance(platforms_block, dict):
        # Allow flat platform keys at top level
        platforms_block = payload if isinstance(payload, dict) else {}

    parsed: Dict[str, Dict[str, object]] = {}
    for platform in platforms:
        raw = platforms_block.get(platform) or platforms_block.get(platform.capitalize())
        if not isinstance(raw, dict):
            continue
        hashtags = raw.get("hashtags") or []
        if isinstance(hashtags, str):
            hashtags = [t.strip() for t in re.split(r"[\s,]+", hashtags) if t.strip()]
        parsed[platform] = {
            "caption": str(raw.get("caption") or "").strip(),
            "hashtags": hashtags if isinstance(hashtags, list) else [],
            "title": str(raw.get("title") or "").strip(),
        }
    return parsed


def _build_caption_prompt(insights: Dict[str, object], tone: str, mode: str, existing_caption: str | None, platform: str) -> str:
    transcript = insights.get("transcript", "").strip()
    audio_summary = insights.get("audio_summary", "").strip()
    descriptions = insights.get("descriptions", [])
    on_screen_text = insights.get("on_screen_text", [])
    tagged_objects = insights.get("tagged_objects", [])

    description_text = " \n".join([f"Frame {idx + 1}: {frame.get('description', '')}" for idx, frame in enumerate(descriptions)])
    screen_text = "; ".join([str(item) for item in on_screen_text if item])
    objects_text = ", ".join([str(item) for item in tagged_objects if item])
    
    # Extract keywords from frames and transcript for SEO optimization
    frame_keywords = _extract_keywords_from_insights(insights)
    keywords_text = ", ".join(frame_keywords[:10]) if frame_keywords else "video content"

    mode_text = "Rewrite the caption for the same video using the existing caption as context." if mode == "rewrite" and existing_caption else "Analyze the video and write viral-ready captions using current internet culture formats."

    platform_name = platform.capitalize() if platform else "TikTok/Instagram"
    
    # 🔥 OPTIMIZED PROMPT for Gemini 2.5 Flash - Detailed but efficient
    # Keep full context for better caption quality while managing token usage
    
    # Intelligently truncate while preserving quality
    max_transcript = 800  # Keep more transcript for context
    max_desc = 500
    max_screen = 300
    
    short_transcript = transcript[:max_transcript] + ("..." if len(transcript) > max_transcript else "")
    short_desc = description_text[:max_desc] + ("..." if len(description_text) > max_desc else "")
    short_screen = screen_text[:max_screen] + ("..." if len(screen_text) > max_screen else "")
    
    # Build rich context for Gemini
    video_context = []
    if short_transcript:
        video_context.append(f"TRANSCRIPT: {short_transcript}")
    if short_desc:
        video_context.append(f"VISUALS: {short_desc}")
    if short_screen:
        video_context.append(f"ON-SCREEN TEXT: {short_screen}")
    if objects_text:
        video_context.append(f"OBJECTS: {objects_text}")
    
    context_str = "\n".join(video_context) or "Video content"
    
    return f"""You are a viral social media content creator. Write NATURAL, HUMAN captions for {platform_name}.

VIDEO ANALYSIS:
{context_str}

Write 3 DIFFERENT caption styles that sound like a real person wrote them:

1. **HOOK** - Start with a question or surprising fact that grabs attention immediately
2. **STORY/POV** - Tell it like a relatable story or "POV:" moment people can connect with
3. **VALUE** - Give practical tips or insights in an easy-to-read format (use numbers, bullets, or emojis)

CAPTION RULES:
✅ Write like you're talking to a friend - natural, conversational, authentic
✅ Use contractions (don't, it's, you're) and casual language for {tone.lower()} tone
✅ Make it sound HUMAN, not AI-generated
✅ Reference specific details from the video (what was said, shown, demonstrated)
✅ Keep it engaging but genuine

HASHTAG RULES:
✅ Extract hashtags ONLY from video content: words actually spoken, text shown on screen, main topics
✅ Use trending hashtags for {platform_name} that match video topic
✅ Mix popular hashtags (10k-1M posts) with niche hashtags (1k-50k posts)
✅ NEVER use generic hashtags like #content, #video, #post, #trending
✅ Total hashtags: 5-10 max (quality over quantity)

TRENDING HASHTAGS for {platform_name}:
- For tech/AI: #aitools #chatgpt #productivity #tech #innovation
- For fitness: #fitness #workout #health #fitnessmotivation #gym
- For food: #foodie #recipe #cooking #foodporn #homemade
- For business: #entrepreneur #business #marketing #success #hustle
- For lifestyle: #lifestyle #motivation #dailyvlog #life #inspiration
(Choose ONLY tags that match this video's actual content)

Return ONLY this JSON format:
{{
  "variations": [
    {{
      "type": "curiosity_hook",
      "caption": "Write attention-grabbing caption here",
      "why_it_works": "Short reason"
    }},
    {{
      "type": "relatable_pov",
      "caption": "Write relatable story caption here",
      "why_it_works": "Short reason"
    }},
    {{
      "type": "value_saveable",
      "caption": "Write valuable tips caption here",
      "why_it_works": "Short reason"
    }}
  ],
  "title": "Catchy title under 60 chars",
  "cta": "Natural call-to-action that fits the video",
  "hashtags": ["#actualtopic1", "#actualtopic2", "#specifickeyword", "#trending1", "#niche1"],
  "emojiSuggestions": ["relevant", "emojis", "only"],
  "primary_keywords": ["main", "video", "topics"]
}}

Remember: Write captions that sound HUMAN, use REAL hashtags from the video, be ACCURATE to the content!"""


def _extract_keywords_from_insights(insights: Dict[str, object]) -> List[str]:
    """Extract relevant keywords from video insights for SEO optimization"""
    keywords = []
    
    # Extract from transcript (most important for SEO)
    transcript = str(insights.get("transcript", "")).strip()
    if transcript:
        # Find capitalized words (likely important terms/brands)
        capitalized = re.findall(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b', transcript)
        keywords.extend(capitalized[:5])
        
        # Find frequently mentioned words (4+ letters)
        words = re.findall(r'\b[a-z]{4,}\b', transcript.lower())
        # Filter out common stop words
        stop_words = {'this', 'that', 'with', 'from', 'have', 'will', 'your', 'they', 'been', 'were', 'their', 'there', 'would', 'about', 'which', 'these', 'could', 'other', 'than', 'then', 'them', 'some', 'what', 'only', 'into', 'just', 'know', 'like', 'time', 'very', 'when', 'make', 'over', 'such', 'even', 'most', 'also', 'here', 'well', 'back', 'through', 'where', 'much', 'before', 'right', 'after', 'should', 'because'}
        meaningful_words = [w for w in words if w not in stop_words]
        word_freq = Counter(meaningful_words).most_common(10)
        keywords.extend([word for word, count in word_freq if count >= 2])
    
    # Extract from on-screen text
    screen_text = insights.get("on_screen_text", [])
    for text in screen_text[:5]:
        if isinstance(text, str) and 3 < len(text) < 30:
            # Clean and add screen text keywords
            clean = re.sub(r'[^\w\s]', ' ', text).strip()
            words = clean.split()
            keywords.extend([w for w in words if len(w) > 3])
    
    # Extract from tagged objects
    objects = insights.get("tagged_objects", [])
    keywords.extend([obj for obj in objects if isinstance(obj, str) and len(obj) > 2])
    
    # Deduplicate while preserving order
    seen = set()
    unique_keywords = []
    for kw in keywords:
        kw_lower = kw.lower()
        if kw_lower not in seen and len(kw_lower) > 2:
            seen.add(kw_lower)
            unique_keywords.append(kw)
    
    return unique_keywords[:15]


def _normalize_hashtag(tag: str) -> str:
    normalized = str(tag).strip().lstrip('#').strip()
    normalized = re.sub(r"[^A-Za-z0-9]", "", normalized)
    return normalized.lower()[:30]


# Weak / garbage tags that often come from OCR fragments or common verbs
_HASHTAG_BLOCKLIST = {
    "content", "video", "post", "trending", "viral", "explore", "explorepage",
    "shorts", "youtube", "facebook", "instagram", "tiktok", "linkedin", "twitter",
    "close", "closing", "turn", "turning", "turns", "call", "calling", "score",
    "scoring", "make", "made", "just", "with", "from", "this", "that", "more",
    "then", "when", "like", "know", "show", "watch", "watching", "learn", "learning",
    "help", "helping", "focus", "team", "deal", "deals", "one", "smart", "solution",
    "genial", "genialx", "peydanisal", "fostsoles", "fostsales", "kkors",
    "reels", "fyp", "foryou", "motivation", "inspiration", "success", "hustle",
    "improve", "improved", "improving", "transform", "enable", "enabling",
    "allowing", "offering", "designed", "platform", "process", "responses",
}

# Known good topic seeds — keep even if short
_HASHTAG_ALLOW_SHORT = {
    "ai", "crm", "b2b", "saas", "seo", "ads", "ml", "nlp", "roi", "kpi",
}


def _is_quality_hashtag(tag: str) -> bool:
    """Reject OCR junk, verbs, and filler so hashtags stay searchable/relevant."""
    normalized = _normalize_hashtag(tag)
    if not normalized:
        return False
    if normalized in _HASHTAG_BLOCKLIST:
        return False
    if normalized in _HASHTAG_ALLOW_SHORT:
        return True
    if len(normalized) < 4:
        return False
    # Gibberish: no vowels in longer tokens
    if len(normalized) >= 5 and not re.search(r"[aeiou]", normalized):
        return False
    # Gibberish: alternating weird consonant clusters / OCR noise
    if re.search(r"(.)\1{3,}", normalized):
        return False
    if re.search(r"[bcdfghjklmnpqrstvwxyz]{5,}", normalized):
        return False
    # Prefer tags that look topical (compound / brand / niche), not bare verbs
    weak_verbs = {
        "close", "turn", "call", "grow", "scale", "boost", "start", "stop",
        "open", "save", "send", "read", "write", "play", "run",
    }
    if normalized in weak_verbs:
        return False
    return True


def refine_hashtags_for_content(
    hashtags: List[str],
    caption: str,
    insights: Dict[str, object],
    platform: str,
    limit: int | None = None,
) -> List[str]:
    """
    Keep only accurate, searchable hashtags tied to the post topic.
    Drops OCR fragments (#genialx) and weak verbs (#close, #turning).
    """
    caption_l = (caption or "").lower()
    transcript = str(insights.get("transcript") or insights.get("audio_summary") or "").lower()
    screen = " ".join(str(x).lower() for x in (insights.get("on_screen_text") or []) if x)
    blob = f"{caption_l} {transcript} {screen}"

    # Brand-like phrases from caption (e.g. Fast Sales 99 -> fastsales99)
    brand_tags = []
    lead_noise = {
        "discover", "introducing", "meet", "welcome", "explore", "watch",
        "learn", "check", "try", "get", "use", "about", "the", "our", "your",
        "improve", "improved", "transform", "enable", "allow", "offering",
        "designed", "this", "comprehensive",
    }
    for match in re.findall(r"\b([A-Z][A-Za-z]+(?:\s+[A-Z0-9][A-Za-z0-9]+){0,3})\b", caption or ""):
        parts = [p for p in match.split() if p.lower() not in lead_noise]
        if not parts:
            continue
        # Prefer concise brand (2-3 tokens), drop long sentence fragments
        compact = _normalize_hashtag(" ".join(parts[:3]))
        if compact and 6 <= len(compact) <= 24 and _is_quality_hashtag(compact):
            brand_tags.append(f"#{compact}")

    scored: List[tuple] = []
    seen = set()

    def consider(tag: str, bonus: int = 0):
        normalized = _normalize_hashtag(tag)
        if not normalized or normalized in seen or not _is_quality_hashtag(normalized):
            return
        seen.add(normalized)
        markup = f"#{normalized}"
        score = bonus
        # Reward tags whose words appear in caption/transcript
        if normalized in re.sub(r"[^a-z0-9]", "", blob):
            score += 5
        # Reward compound topical tags
        if len(normalized) >= 8:
            score += 2
        if any(part in normalized for part in ("sales", "crm", "lead", "ai", "automat", "market", "business")):
            score += 3
        # Penalize bare short tokens not clearly topical
        if len(normalized) <= 5 and normalized not in _HASHTAG_ALLOW_SHORT:
            score -= 2
        scored.append((score, markup))

    for tag in brand_tags:
        consider(tag, bonus=8)
    for tag in hashtags or []:
        consider(tag, bonus=0)

    # Topic fallbacks from caption if everything was filtered out
    topic_fallbacks = {
        "sales": ["#salesautomation", "#leadgeneration", "#aisales", "#crm"],
        "crm": ["#crm", "#salesautomation", "#leadgeneration"],
        "lead": ["#leadgeneration", "#salesautomation", "#aisales"],
        "ai": ["#aisales", "#artificialintelligence", "#automation"],
    }
    if not scored:
        for key, tags in topic_fallbacks.items():
            if key in blob:
                for tag in tags:
                    consider(tag, bonus=1)

    scored.sort(key=lambda item: item[0], reverse=True)
    if limit is None:
        limit = min(
            _platform_hashtag_limit(platform),
            int(PLATFORM_COPY_RULES.get(platform, PLATFORM_COPY_RULES["generic"])["hashtag_limit"]),
        )
    return [tag for _, tag in scored[: max(1, int(limit))]]


def _platform_hashtag_limit(platform: str) -> int:
    limits = {
        "instagram": 30,
        "youtube": 15,
        "linkedin": 10,
        "facebook": 20,
        "twitter": 3,
        "tiktok": 5,
    }
    return limits.get(platform.lower(), 10)


def get_platform_trending_hashtags(
    platform: str,
    insights: Dict[str, object],
    limit: int | None = None,
) -> List[str]:
    """
    Generate TRENDING hashtags from video content with intelligent topic detection.
    Priority: Niche-specific (from video) > Trending (platform) > Generic
    """
    platform = platform.lower()
    max_tags = limit if limit is not None else _platform_hashtag_limit(platform)
    transcript = str(insights.get("transcript", "") or "").lower()
    screen_text = [str(item).lower() for item in insights.get("on_screen_text", []) if item]
    objects = [str(item).lower() for item in insights.get("tagged_objects", []) if item]

    # Common stop words to exclude
    stop_words = {
        'this', 'that', 'with', 'from', 'have', 'will', 'your', 'they', 
        'been', 'were', 'their', 'there', 'would', 'about', 'which', 'these',
        'could', 'other', 'than', 'then', 'them', 'some', 'what', 'only',
        'into', 'just', 'know', 'like', 'time', 'very', 'when', 'make',
        'more', 'here', 'well', 'back', 'such', 'even', 'also', 'going',
        'want', 'need', 'today', 'show', 'really', 'things', 'thing'
    }
    
    # Detect video topic/niche automatically
    topics = {
        'tech': ['ai', 'technology', 'software', 'app', 'digital', 'coding', 'tech', 'computer', 'automation', 'chatgpt', 'programming'],
        'fitness': ['workout', 'fitness', 'exercise', 'gym', 'training', 'health', 'muscle', 'cardio', 'strength', 'yoga'],
        'food': ['recipe', 'cooking', 'food', 'kitchen', 'meal', 'cook', 'bake', 'delicious', 'tasty', 'dish'],
        'business': ['business', 'entrepreneur', 'marketing', 'sales', 'revenue', 'startup', 'company', 'growth', 'profit'],
        'lifestyle': ['lifestyle', 'vlog', 'daily', 'routine', 'morning', 'life', 'motivation', 'inspiration'],
        'travel': ['travel', 'trip', 'destination', 'adventure', 'explore', 'journey', 'tourist', 'vacation'],
        'education': ['learn', 'tutorial', 'guide', 'tips', 'how', 'education', 'teach', 'course', 'training'],
        'fashion': ['fashion', 'style', 'outfit', 'clothes', 'dress', 'wear', 'look', 'trend', 'ootd'],
        'beauty': ['makeup', 'beauty', 'skincare', 'cosmetics', 'hair', 'skin', 'glam', 'tutorial'],
        'gaming': ['game', 'gaming', 'gamer', 'play', 'gameplay', 'stream', 'twitch', 'esports']
    }
    
    detected_topics = []
    combined_text = f"{transcript} {' '.join(screen_text)}"
    
    for topic, keywords in topics.items():
        if any(keyword in combined_text for keyword in keywords):
            detected_topics.append(topic)
    
    # Extract content-specific keywords
    keywords = []
    
    # Prioritize capitalized words (brands, proper nouns)
    if insights.get("transcript"):
        capitalized = re.findall(r'\b[A-Z][a-z]{3,}\b', insights.get("transcript", ""))
        keywords.extend([w.lower() for w in capitalized if w.lower() not in stop_words])
    
    # Extract from transcript (longer words, frequent words)
    if transcript:
        words = re.findall(r"\b[a-z]{4,}\b", transcript)
        meaningful_words = [w for w in words if w not in stop_words]
        
        # Get frequently mentioned words (mentioned 2+ times = important)
        from collections import Counter
        word_freq = Counter(meaningful_words).most_common(20)
        keywords.extend([word for word, count in word_freq if count >= 2])
    
    # Extract from on-screen text (high priority)
    for text in screen_text:
        words = re.findall(r"\b[a-z]{3,}\b", text)
        keywords.extend([w for w in words if w not in stop_words])
    
    # Add detected objects
    keywords.extend([obj for obj in objects if len(obj) > 2])

    # Platform-specific TRENDING hashtags (based on detected topics)
    trending_by_topic = {
        'tech': {
            'instagram': ['aitools', 'technology', 'innovation', 'techreels', 'ai'],
            'tiktok': ['techtok', 'aitools', 'techlife', 'innovation'],
            'youtube': ['tech', 'technology', 'ai', 'tutorial'],
            'linkedin': ['technology', 'innovation', 'digitaltransformation', 'ai'],
        },
        'fitness': {
            'instagram': ['fitnessreels', 'fitnessmotivation', 'gymlife', 'workoutvideos', 'fitspo'],
            'tiktok': ['fitnesstiktok', 'workouttok', 'gymtok', 'fittok'],
            'youtube': ['fitness', 'workout', 'fitnesstips', 'gym'],
            'linkedin': ['wellness', 'health', 'worklifebalance'],
        },
        'food': {
            'instagram': ['foodreels', 'foodporn', 'instafood', 'foodie', 'yummy'],
            'tiktok': ['foodtok', 'cookingtok', 'recipetok', 'foodie'],
            'youtube': ['recipe', 'cooking', 'foodvideo', 'homecooking'],
        },
        'business': {
            'instagram': ['entrepreneurship', 'businessmindset', 'hustlehard', 'startuplife'],
            'tiktok': ['businesstok', 'entrepreneurtok', 'moneytok', 'hustletok'],
            'youtube': ['business', 'entrepreneur', 'startup', 'businesstips'],
            'linkedin': ['entrepreneurship', 'business', 'leadership', 'startup', 'innovation'],
        },
        'lifestyle': {
            'instagram': ['lifestylereels', 'dailyvlog', 'vlogger', 'lifestyleblogger'],
            'tiktok': ['lifestyletok', 'vlogtok', 'dailylife'],
            'youtube': ['vlog', 'lifestyle', 'dailyvlog'],
        },
        'travel': {
            'instagram': ['travelreels', 'travelgram', 'wanderlust', 'instatravel', 'travelphotography'],
            'tiktok': ['traveltok', 'traveltiktok', 'wanderlust'],
            'youtube': ['travel', 'travelvlog', 'adventure'],
        }
    }
    
    # Build hashtag list
    content_tags = []
    seen_normalized = set()
    
    # 1. Add video-specific keywords (most important) — skip weak/OCR junk
    for word in keywords[:30]:
        tag = _normalize_hashtag(word)
        if tag and _is_quality_hashtag(tag) and len(tag) >= 5 and tag not in seen_normalized:
            seen_normalized.add(tag)
            content_tags.append(tag)
    
    # 2. Add topic-specific trending hashtags
    for topic in detected_topics[:2]:  # Max 2 topics
        if topic in trending_by_topic:
            platform_trends = trending_by_topic[topic].get(platform, trending_by_topic[topic].get('instagram', []))
            for trend in platform_trends[:3]:  # Add 3 trending tags per topic
                normalized = _normalize_hashtag(trend)
                if normalized and normalized not in seen_normalized:
                    seen_normalized.add(normalized)
                    content_tags.append(normalized)
    
    # 3. Add platform-specific viral tags (only 1-2)
    platform_viral = {
        'instagram': ['reels', 'viral'],
        'tiktok': ['fyp', 'foryou'],
        'youtube': ['shorts', 'youtube'],
        'linkedin': ['professional', 'career'],
        'facebook': ['trending'],
        'twitter': ['viral']
    }.get(platform, ['viral'])
    
    for viral_tag in platform_viral[:1]:  # Only add 1 platform tag
        normalized = _normalize_hashtag(viral_tag)
        if normalized and normalized not in seen_normalized:
            seen_normalized.add(normalized)
            content_tags.append(normalized)
    
    # Limit to platform max / requested count
    final_tags = content_tags[: max(1, int(max_tags))]
    
    return [f"#{tag}" for tag in final_tags]


def merge_and_score_hashtags(
    generated: List[str],
    trending: List[str],
    platform: str,
    limit: int | None = None,
) -> List[str]:
    ordered = []
    seen = set()

    def add_tag(tag: str):
        normalized = _normalize_hashtag(tag)
        if not normalized:
            return
        markup = f"#{normalized}"
        if markup not in seen:
            seen.add(markup)
            ordered.append(markup)

    for tag in generated:
        add_tag(tag)
    for tag in trending:
        add_tag(tag)

    max_tags = limit if limit is not None else _platform_hashtag_limit(platform)
    return ordered[: max(1, int(max_tags))]


def _format_platform_caption(caption: str, hashtags: List[str], platform: str) -> str:
    caption = caption.strip()
    hashtag_str = " ".join(hashtags)
    platform = platform.lower()

    if platform in ["instagram", "tiktok"]:
        return f"{caption}\n\n{hashtag_str}" if hashtag_str else caption
    if platform == "twitter":
        full_text = f"{caption} {hashtag_str}".strip()
        if len(full_text) > 280:
            available = 280 - len(hashtag_str) - 1
            trimmed = caption[:max(0, available)].rstrip()
            return f"{trimmed} {hashtag_str}".strip()
        return full_text
    if platform == "youtube":
        return f"{caption}\n\n{hashtag_str}" if hashtag_str else caption
    if platform == "linkedin":
        return f"{caption}\n\n{hashtag_str}" if hashtag_str else caption
    if platform == "facebook":
        return f"{caption}\n\n{hashtag_str}" if hashtag_str else caption
    return f"{caption}\n\n{hashtag_str}" if hashtag_str else caption

def _call_llm(
    prompt: str,
    insights: Dict[str, object],
    tone: str,
    mode: str,
    existing_caption: str | None,
    fast: bool = False,
) -> str:
    """
    Call LLM (Gemini or fallback) with EXPLICIT logging.
    CRITICAL: Must log whether Gemini was called, succeeded, or fell back to local.
    """
    logger.info("🤖 Attempting to call Gemini API...")
    
    if GEMINI_API_KEY:
        logger.info("✅ GEMINI_API_KEY is set - calling Gemini")
        gemini_response = _call_gemini(prompt, fast=fast)
        
        if gemini_response:
            logger.info("✅ GEMINI RETURNED RESPONSE: %d characters", len(gemini_response))
            return gemini_response
        else:
            logger.error("❌ GEMINI CALL FAILED - falling back to local caption generation")
            logger.error("   Check Gemini API logs above for error details")
    else:
        logger.warning("⚠️  GEMINI_API_KEY NOT SET - using local caption generation")
    
    logger.info("🔄 Using local fallback caption generator")
    return _local_caption_json(insights, tone, mode, existing_caption)


def _call_gemini(prompt: str, fast: bool = False) -> str:
    """Call Gemini API with proper authentication - supports both OAuth and API keys"""
    if not GEMINI_API_KEY:
        logger.warning("No GEMINI_API_KEY configured; skipping Gemini call")
        return ""
    
    # Use model and URL from .env (validated at module load)
    model = GEMINI_MODEL
    base_url = GEMINI_API_URL
    
    # Fast mode: lower latency for caption/hashtag generation
    generation_config = {
        "temperature": 0.7 if fast else 0.9,
        "maxOutputTokens": 2048 if fast else 8192,
        "topP": 0.9 if fast else 0.95,
        "topK": 40 if fast else 64,
        "candidateCount": 1,
        "responseMimeType": "application/json",
    }
    # Disable thinking budget on Gemini 2.5 when possible (major latency win)
    if fast and "2.5" in str(model):
        generation_config["thinkingConfig"] = {"thinkingBudget": 0}

    # Gemini API payload structure
    payload = {
        "contents": [{
            "parts": [{
                "text": prompt
            }]
        }],
        "generationConfig": generation_config,
    }
    
    # Try OAuth token format first (new Gemini standard)
    if GEMINI_API_KEY.startswith("AQ."):
        logger.info("Using OAuth 2.0 token authentication (AQ.)")
        
        # Try Google AI Studio endpoint with OAuth
        gemini_url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {GEMINI_API_KEY}"
        }
        
        try:
            logger.info("🤖 Calling Gemini API with OAuth token: %s", gemini_url)
            response = requests.post(gemini_url, headers=headers, json=payload, timeout=30)
            
            if response.status_code == 200:
                result = response.json()
                text = _extract_gemini_text(result)
                if text:
                    logger.info("✅ Gemini API call successful with OAuth token")
                    return text
            
            # OAuth with v1beta failed, try v1 endpoint
            logger.warning(f"OAuth v1beta failed ({response.status_code}), trying v1 endpoint...")
            gemini_url_v1 = f"https://generativelanguage.googleapis.com/v1/models/{model}:generateContent"
            
            response = requests.post(gemini_url_v1, headers=headers, json=payload, timeout=30)
            
            if response.status_code == 200:
                result = response.json()
                text = _extract_gemini_text(result)
                if text:
                    logger.info("✅ Gemini API call successful with OAuth token (v1 endpoint)")
                    return text
            
            error_body = response.text[:500]
            logger.error(f"❌ OAuth authentication failed on both endpoints: {response.status_code}")
            logger.error(f"   Error: {error_body}")
            
            # Check if it's an API key service blocked error
            if "API_KEY_SERVICE_BLOCKED" in error_body:
                logger.error("=" * 70)
                logger.error("🔴 GEMINI API AUTHENTICATION ISSUE")
                logger.error("=" * 70)
                logger.error("Google has changed Gemini API authentication.")
                logger.error("")
                logger.error("OPTION 1: Use Google Cloud Project API Key")
                logger.error("  1. Go to: https://console.cloud.google.com/apis/credentials")
                logger.error("  2. Select or create a project")
                logger.error("  3. Click 'Create Credentials' → 'API Key'")
                logger.error("  4. Copy the key (starts with AIza...)")
                logger.error("  5. Enable 'Generative Language API' for your project:")
                logger.error("     https://console.cloud.google.com/apis/library/generativelanguage.googleapis.com")
                logger.error("")
                logger.error("OPTION 2: Use Vertex AI (Recommended for production)")
                logger.error("  OAuth tokens from AI Studio don't work for REST API calls.")
                logger.error("  Consider using Vertex AI Gemini API instead.")
                logger.error("=" * 70)
            
            return ""
            
        except Exception as e:
            logger.exception(f"Error with OAuth token: {e}")
            return ""
    
    # API Key format (AIza...)
    else:
        logger.info("Using API key authentication (AIza...)")
        gemini_url = f"{base_url}/{model}:generateContent"
        headers = {"Content-Type": "application/json"}
        params = {"key": GEMINI_API_KEY}
        
        try:
            logger.info("🤖 Calling Gemini API with API key: %s (fast=%s)", gemini_url, fast)
            timeout = 20 if fast else 30
            response = requests.post(gemini_url, headers=headers, params=params, json=payload, timeout=timeout)

            # Retry without thinkingConfig / responseMimeType if the model rejects them
            if response.status_code == 400 and (
                "thinkingConfig" in payload["generationConfig"]
                or payload["generationConfig"].get("responseMimeType")
            ):
                logger.warning("Gemini rejected generationConfig; retrying with simpler config")
                payload["generationConfig"].pop("thinkingConfig", None)
                payload["generationConfig"].pop("responseMimeType", None)
                response = requests.post(
                    gemini_url, headers=headers, params=params, json=payload, timeout=timeout
                )
            
            if response.status_code == 200:
                result = response.json()
                
                if not fast:
                    logger.debug("Gemini raw response: %s", json.dumps(result)[:2000])
                
                # Check if response is complete or truncated
                if "candidates" in result and result["candidates"]:
                    candidate = result["candidates"][0]
                    finish_reason = candidate.get("finishReason", "UNKNOWN")
                    logger.info(f"🏁 Finish Reason: {finish_reason}")
                    
                    if finish_reason == "MAX_TOKENS":
                        logger.error("⚠️  GEMINI STOPPED DUE TO MAX_TOKENS! Increase maxOutputTokens in config")
                    elif finish_reason == "SAFETY":
                        logger.error("⚠️  GEMINI STOPPED DUE TO SAFETY FILTERS!")
                
                text = _extract_gemini_text(result)
                if text:
                    logger.info("✅ Gemini API call successful with API key")
                    logger.info(f"📊 Extracted text length: {len(text)} characters")
                    if len(text) < 200:
                        logger.warning(f"⚠️  Response seems short ({len(text)} chars), full text: {text}")
                    return text
                else:
                    logger.error("❌ Text extraction returned empty")
                    return ""
            else:
                error_body = response.text[:500]
                logger.error(f"❌ API key authentication failed: {response.status_code}")
                logger.error(f"   Error: {error_body}")
                
                if response.status_code == 400:
                    logger.error("   Check if model name is correct: %s", model)
                elif response.status_code == 403:
                    logger.error("   API key may not have access to Generative Language API")
                    logger.error("   Enable it at: https://console.cloud.google.com/apis/library/generativelanguage.googleapis.com")
            
            return ""
            
        except Exception as e:
            logger.exception(f"Error with API key: {e}")
            return ""


def _extract_gemini_text(result: dict) -> str:
    """Extract text from Gemini API response"""
    if not isinstance(result, dict):
        return str(result)
    
    # Gemini v1beta format: candidates[0].content.parts[0].text
    if "candidates" in result and isinstance(result["candidates"], list) and result["candidates"]:
        first_candidate = result["candidates"][0]
        if isinstance(first_candidate, dict):
            # Check for content.parts structure
            if "content" in first_candidate:
                content = first_candidate["content"]
                if isinstance(content, dict) and "parts" in content:
                    parts = content["parts"]
                    if isinstance(parts, list) and parts:
                        # CRITICAL FIX: Gemini may return response in MULTIPLE parts
                        # Concatenate ALL parts, not just parts[0]
                        full_text = ""
                        for part in parts:
                            if isinstance(part, dict) and "text" in part:
                                full_text += part["text"]
                        
                        if full_text:
                            logger.info(f"📝 Extracted {len(parts)} part(s) from Gemini, total: {len(full_text)} chars")
                            # Clean markdown code blocks if present
                            cleaned_text = _clean_json_from_markdown(full_text)
                            return cleaned_text
            
            # Legacy formats
            if "output" in first_candidate:
                raw_text = str(first_candidate["output"])
                return _clean_json_from_markdown(raw_text)
            if "text" in first_candidate:
                raw_text = str(first_candidate["text"])
                return _clean_json_from_markdown(raw_text)
    
    # Fallback: check for direct text field
    if "text" in result:
        raw_text = str(result["text"])
        return _clean_json_from_markdown(raw_text)
    if "output" in result:
        raw_text = str(result["output"])
        return _clean_json_from_markdown(raw_text)
    
    logger.warning("Could not extract text from Gemini response, returning raw JSON")
    return json.dumps(result)


def _clean_json_from_markdown(text: str) -> str:
    """
    Remove markdown code block formatting from JSON responses.
    Gemini often wraps JSON in ```json ... ```
    """
    if not text:
        return text
    
    # Remove markdown code blocks
    # Pattern: ```json ... ``` or ``` ... ```
    import re
    
    # Try to extract JSON from code blocks
    patterns = [
        r'```json\s*(.*?)\s*```',  # ```json { } ```
        r'```\s*(.*?)\s*```',       # ``` { } ```
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text, re.DOTALL)
        if match:
            cleaned = match.group(1).strip()
            logger.debug(f"Extracted JSON from markdown code block")
            return cleaned
    
    # If no code blocks found, return as-is (might already be clean JSON)
    return text.strip()


def _local_caption_json(insights: Dict[str, object], tone: str, mode: str, existing_caption: str | None) -> str:
    payload = _local_caption_payload(insights, tone, mode, existing_caption)
    return json.dumps(payload)


def _local_caption_payload(insights: Dict[str, object], tone: str, mode: str, existing_caption: str | None) -> Dict[str, object]:
    """
    Generate caption from video insights WITHOUT any hardcoded content.
    This is the fallback when Gemini API is not available.
    Uses ONLY data from the actual video: transcript, frames, on-screen text.
    """
    descriptions = insights.get("descriptions", [])
    screen_text = [str(item) for item in insights.get("on_screen_text", []) if item]
    transcript = str(insights.get("transcript", "")).strip()
    audio_summary = str(insights.get("audio_summary", "")).strip()
    objects = [str(item) for item in insights.get("tagged_objects", []) if item]

    # Build engaging social media caption from ACTUAL video content
    if mode == "rewrite" and existing_caption:
        caption_text = f"A fresh take: {existing_caption.strip()}"
    else:
        caption_parts = []
        
        # Use transcript as primary source (most informative)
        if transcript and len(transcript) > 20:
            # Extract first meaningful sentences
            sentences = [s.strip() for s in transcript.split(".") if len(s.strip()) > 15]
            
            if sentences:
                # Create hook from first sentence
                first_sentence = sentences[0].strip()
                
                # Create POV-style or question hook if possible
                if "you" in first_sentence.lower() or "your" in first_sentence.lower():
                    # Already has "you" - use as is
                    hook = first_sentence
                elif len(first_sentence) < 60:
                    # Short sentence - use directly
                    hook = first_sentence
                else:
                    # Long sentence - create question
                    # Extract key noun/verb from sentence
                    words = first_sentence.split()[:8]
                    hook = f"What if {' '.join(words).lower()}?"
                
                caption_parts.append(hook + ".")
                
                # Add context from next 1-2 sentences if available
                if len(sentences) > 1:
                    context = " ".join(sentences[1:3])
                    if len(context) < 150:
                        caption_parts.append("")  # Empty line
                        caption_parts.append(context + ".")
            else:
                # No good sentences - use raw transcript (shortened)
                if len(transcript) < 200:
                    caption_parts.append(transcript)
                else:
                    caption_parts.append(transcript[:197] + "...")
        
        # Fallback: Use on-screen text if no transcript
        elif screen_text:
            # Use clean on-screen text as caption
            clean_text = [t.strip() for t in screen_text if 5 < len(t) < 100][:3]
            if clean_text:
                caption_parts.append(clean_text[0])
                if len(clean_text) > 1:
                    caption_parts.append("")
                    caption_parts.append("Learn more: " + ", ".join(clean_text[1:]))
            else:
                caption_parts.append("Watch to discover what's inside this video.")
        
        # Fallback: Use frame descriptions
        elif descriptions:
            desc_texts = [frame.get("description", "") for frame in descriptions if frame.get("description")]
            if desc_texts:
                # Use first description
                caption_parts.append(desc_texts[0])
            else:
                caption_parts.append("A visual story captured in this video.")
        
        # Final fallback
        else:
            if tone.lower() == "professional":
                caption_parts.append("Professional video content showcasing key insights.")
            else:
                caption_parts.append("Check out this video!")
        
        caption_text = "\n".join(caption_parts)
    
    # Ensure reasonable length (optimal: 125-200 chars)
    if len(caption_text) > 280:
        caption_text = caption_text[:277].rstrip() + "..."

    # Generate hashtags from ACTUAL content (no hardcoded hashtags)
    def _clean_tag(word: str) -> str:
        w = re.sub(r"[^A-Za-z0-9]", "", word)
        return w[:30].lower()

    def _is_meaningful_word(word: str) -> bool:
        """Check if word is meaningful for hashtags"""
        if len(word) < 3:
            return False
        # Exclude common stop words
        stop_words = {'the', 'and', 'for', 'are', 'but', 'not', 'you', 'all', 'can', 'her', 'was', 'one', 'our', 'out', 'day', 'get', 'has', 'him', 'his', 'how', 'its', 'may', 'new', 'now', 'old', 'see', 'two', 'who', 'boy', 'did', 'she', 'too', 'use', 'that', 'this', 'have', 'from', 'they', 'with', 'what', 'been', 'more', 'when', 'your', 'into'}
        return word.lower() not in stop_words

    candidates: List[str] = []
    
    # Extract keywords from transcript (prioritize capitalized and longer words)
    if transcript:
        # Capitalized words (likely important terms/names)
        capitalized = re.findall(r'\b[A-Z][a-z]{2,}\b', transcript)
        candidates.extend([w for w in capitalized if _is_meaningful_word(w)])
        
        # Longer words from transcript
        longer_words = re.findall(r'\b[a-z]{5,}\b', transcript.lower())
        candidates.extend([w for w in longer_words if _is_meaningful_word(w)])
    
    # Add cleaned screen text
    for text in screen_text[:10]:
        if len(text) > 3 and len(text) < 30:
            words = re.findall(r'\b[A-Za-z]{4,}\b', text)
            candidates.extend([w for w in words if _is_meaningful_word(w)])
    
    # Add objects
    candidates.extend(objects)

    # Clean and count frequency
    cleaned = [_clean_tag(c) for c in candidates if c and _is_meaningful_word(c)]
    freq = Counter(cleaned).most_common(12)
    hashtags = [f"#{tag}" for tag, count in freq if len(tag) > 2 and count >= 1][:8]
    
    # Only add generic hashtags if we have NO content-based hashtags
    if not hashtags:
        # Generic but not hardcoded - based on tone
        if tone.lower() == "professional":
            hashtags = ["#professional", "#content"]
        elif tone.lower() == "casual":
            hashtags = ["#video", "#content"]
        else:
            hashtags = ["#video"]

    # Title: Extract from content, not hardcoded
    title = ""
    if screen_text:
        # Use first meaningful screen text as title
        for text in screen_text:
            if 5 < len(text) < 60 and any(c.isupper() for c in text):
                title = text.strip()
                break
    
    if not title and transcript:
        # Use first sentence from transcript
        sentences = [s.strip() for s in transcript.split(".") if len(s.strip()) > 10]
        if sentences:
            first_sentence = sentences[0]
            if len(first_sentence) < 70:
                title = first_sentence
            else:
                # Shorten to key words
                words = first_sentence.split()[:8]
                title = ' '.join(words) + "..."
    
    if not title:
        # Fallback to tone-based title
        title = f"{tone} video content"

    # CTA: Generic, natural call-to-action
    cta = "Watch to see more!"
    if transcript and len(transcript) > 100:
        # CTA based on transcript length/complexity
        cta = "Check out the full video for all the details."
    elif screen_text:
        cta = "See what's inside this video."

    # Emoji suggestions based on ACTUAL content analysis
    emoji_suggestions: List[str] = []
    if transcript:
        transcript_lower = transcript.lower()
        
        # Detect emoji based on content themes (not hardcoded topics)
        content_emojis = []
        
        # Technology/AI themes
        if any(word in transcript_lower for word in ["ai", "technology", "tech", "software", "app", "digital"]):
            content_emojis.extend(["💻", "🤖", "⚡"])
        # Business/sales themes
        if any(word in transcript_lower for word in ["business", "sales", "revenue", "profit", "growth", "market"]):
            content_emojis.extend(["📈", "💼", "🎯"])
        # Education/learning themes
        if any(word in transcript_lower for word in ["learn", "training", "education", "teach", "course", "study"]):
            content_emojis.extend(["📚", "🎓", "💡"])
        # Creative/design themes
        if any(word in transcript_lower for word in ["design", "creative", "art", "create", "build", "make"]):
            content_emojis.extend(["🎨", "✨", "🚀"])
        
        emoji_suggestions = content_emojis[:3] if content_emojis else ["🎬", "👀", "✨"]
    else:
        # Generic video emojis only if no transcript
        emoji_suggestions = ["🎬", "📱"]

    return {
        "caption": caption_text,
        "title": title,
        "cta": cta,
        "hashtags": hashtags,
        "emojiSuggestions": emoji_suggestions,
    }


def _fallback_caption(prompt: str) -> str:
    """Minimal fallback when everything fails - no hardcoded content"""
    return json.dumps({
        "caption": "Watch this video.",
        "title": "Video Content",
        "cta": "See more in the full video.",
        "hashtags": ["#video"],
        "emojiSuggestions": ["🎬"],
    })


def _parse_response_text(response_text: str, insights: Dict[str, object], tone: str) -> Dict[str, object]:
    """
    Parse LLM response with EXPLICIT logging.
    CRITICAL: Must log whether JSON parsing succeeded or failed.
    """
    import json
    import re

    try:
        logger.info("📋 Parsing LLM response...")
        logger.debug(f"Raw response length: {len(response_text)}")
        logger.debug(f"Raw response preview: {response_text[:200]}")
        
        # Clean markdown code blocks if present
        cleaned_text = response_text.strip()
        
        # Remove markdown code blocks: ```json ... ``` or ``` ... ```
        if cleaned_text.startswith("```"):
            # Find the content between code blocks
            patterns = [
                r'```json\s*(.*?)\s*```',  # ```json { } ```
                r'```\s*(.*?)\s*```',       # ``` { } ```
            ]
            
            for pattern in patterns:
                match = re.search(pattern, cleaned_text, re.DOTALL)
                if match:
                    cleaned_text = match.group(1).strip()
                    logger.info(f"✅ Extracted JSON from markdown code block")
                    break
        
        logger.debug(f"Cleaned text length: {len(cleaned_text)}")
        logger.debug(f"Cleaned text preview: {cleaned_text[:200]}")
        
        payload = json.loads(cleaned_text)
        logger.info("✅ JSON PARSING SUCCESSFUL")
        
        # Handle new variations format from Gemini
        if "variations" in payload and isinstance(payload["variations"], list):
            logger.info(f"✅ Found {len(payload['variations'])} caption variations from Gemini")
            variations = payload["variations"]
            
            # Use the first variation as primary caption, or combine insights
            primary_caption = ""
            if len(variations) > 0:
                # Combine all three variations for maximum value
                captions_text = []
                for var in variations:
                    if isinstance(var, dict) and "caption" in var:
                        captions_text.append(var["caption"])
                
                # For short-form, use curiosity hook
                # For long-form, combine for value
                if len(captions_text) > 0:
                    primary_caption = captions_text[0]  # Primary is curiosity hook
                    
            payload["caption"] = primary_caption or str(payload.get("caption", _simple_caption(insights, tone)))
            payload["caption_variations"] = variations  # Keep all variations
        else:
            logger.warning("⚠️  No 'variations' found in response - using simple caption format")
        
    except json.JSONDecodeError as e:
        logger.error(f"❌ JSON PARSING FAILED: {e}")
        logger.error(f"   Full raw response ({len(response_text)} chars): {response_text}")
        logger.info("🔄 Falling back to simple caption")
        
        # Fallback to simple caption
        payload = {
            "caption": _simple_caption(insights, tone),
            "title": _simple_title(tone),
            "cta": _simple_cta(),
            "hashtags": ["#video", "#content"],
            "emojiSuggestions": ["🎬", "📱"],
        }
    except Exception as e:
        logger.exception(f"❌ UNEXPECTED ERROR parsing response: {e}")
        payload = {
            "caption": _simple_caption(insights, tone),
            "title": _simple_title(tone),
            "cta": _simple_cta(),
            "hashtags": ["#video", "#content"],
            "emojiSuggestions": ["🎬", "📱"],
        }

    return {
        "caption": str(payload.get("caption", _simple_caption(insights, tone))),
        "caption_variations": payload.get("caption_variations", payload.get("variations", [])),
        "title": str(payload.get("title", _simple_title(tone))),
        "cta": str(payload.get("cta", _simple_cta())),
        "hashtags": payload.get("hashtags", ["#video", "#content"]),
        "emojiSuggestions": payload.get("emojiSuggestions", ["🎬", "📱"]),
        "primary_keywords": payload.get("primary_keywords", []),
        "analysis": insights,
    }


def _simple_caption(insights: Dict[str, object], tone: str) -> str:
    description = " ".join([frame.get("description", "") for frame in insights.get("descriptions", [])])[:180]
    return f"{tone} video highlight: {description.strip() or 'A strong visual and audio story from the uploaded video.'}"


def _simple_title(tone: str) -> str:
    return f"{tone} video highlight"


def _simple_cta() -> str:
    return "Watch it till the end and see what stands out to you."
