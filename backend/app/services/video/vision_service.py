from pathlib import Path
from typing import Dict, List
import logging

logger = logging.getLogger(__name__)

try:
    from PIL import Image
except ImportError:
    Image = None
    logger.warning("PIL not available - image analysis will be limited")

try:
    from transformers import pipeline
except ImportError:
    pipeline = None
    logger.warning("transformers not available - using fallback descriptions")


def analyze_frames(frames: List[Path]) -> List[Dict[str, object]]:
    """
    Analyze video frames to extract visual descriptions and objects.
    This is CRITICAL for caption quality - poor descriptions = poor captions.
    """
    if not frames:
        logger.warning("No frames provided for analysis")
        return []

    analyzer = _load_image_analyzer()
    insights: List[Dict[str, object]] = []
    
    logger.info(f"Analyzing {len(frames)} frames with {'BLIP2 model' if analyzer else 'OCR-based fallback'}")

    for idx, frame in enumerate(frames):
        description = ""
        objects: List[str] = []

        if analyzer is not None:
            # Use BLIP2 model for accurate descriptions
            description = _describe_frame_with_pipeline(frame, analyzer)
            objects = _extract_objects_from_description(description)
            logger.info(f"Frame {idx+1}: {description[:80]}...")
        else:
            # Enhanced fallback - try to extract info from filename and use OCR
            description = _describe_frame_enhanced_fallback(frame)
            objects = _extract_objects_from_enhanced_description(description)
            logger.warning(f"Frame {idx+1}: Using fallback description (BLIP2 not available)")

        insights.append({
            "frame": frame.name,
            "description": description,
            "objects": objects,
        })

    return insights


def _load_image_analyzer():
    """Load BLIP image captioning model (not BLIP2)"""
    if pipeline is None:
        logger.warning("transformers not available - cannot load BLIP")
        return None

    try:
        logger.info("Loading BLIP image captioning model for frame analysis...")
        # Use "image-text-to-text" for newer transformers, or try "image-to-text" as fallback
        try:
            analyzer = pipeline("image-text-to-text", model="Salesforce/blip-image-captioning-base")
            logger.info("✅ BLIP model loaded successfully (image-text-to-text pipeline)")
            return analyzer
        except Exception as e1:
            logger.warning(f"Failed with image-text-to-text pipeline: {e1}")
            logger.info("Trying alternative: image-to-text pipeline...")
            try:
                # Fallback for older transformers versions
                from transformers import BlipProcessor, BlipForConditionalGeneration
                processor = BlipProcessor.from_pretrained("Salesforce/blip-image-captioning-base")
                model = BlipForConditionalGeneration.from_pretrained("Salesforce/blip-image-captioning-base")
                logger.info("✅ BLIP model loaded successfully (direct model loading)")
                return {"processor": processor, "model": model, "type": "direct"}
            except Exception as e2:
                logger.error(f"Failed with direct model loading: {e2}")
                raise Exception("Both pipeline and direct loading failed")
    except Exception as e:
        logger.error(f"Failed to load BLIP model: {e}")
        return None


def _describe_frame_with_pipeline(frame: Path, analyzer) -> str:
    """Use BLIP to generate frame description"""
    try:
        if Image is not None:
            image = Image.open(frame).convert("RGB")
            
            # Check if analyzer is a pipeline or direct model
            if isinstance(analyzer, dict) and analyzer.get("type") == "direct":
                # Direct model usage
                processor = analyzer["processor"]
                model = analyzer["model"]
                
                inputs = processor(image, return_tensors="pt")
                out = model.generate(**inputs, max_new_tokens=60)
                text = processor.decode(out[0], skip_special_tokens=True)
                logger.debug(f"BLIP described frame as: {text}")
                return text
            else:
                # Pipeline usage
                results = analyzer(image, max_new_tokens=60)
                if isinstance(results, list) and results:
                    text = str(results[0].get("generated_text", results[0]))
                    logger.debug(f"BLIP described frame as: {text}")
                    return text
    except Exception as e:
        logger.error(f"BLIP analysis failed for {frame.name}: {e}")
    
    return _describe_frame_enhanced_fallback(frame)


def _describe_frame_enhanced_fallback(frame: Path) -> str:
    """
    Enhanced fallback when BLIP2 is not available.
    Instead of generic text, try to infer from OCR context.
    This is CRITICAL - generic descriptions kill caption quality.
    """
    # Try to use OCR to build description
    try:
        from .ocr_service import extract_text_from_frames
        
        ocr_texts = extract_text_from_frames([frame])
        if ocr_texts and len(ocr_texts) > 0:
            # Clean and use OCR text to build description
            clean_texts = []
            for text in ocr_texts:
                if isinstance(text, str) and 3 < len(text) < 100:
                    # Remove obvious OCR noise
                    if not any(char in text for char in ['@', '|', '_', '=']):
                        clean_texts.append(text)
            
            if clean_texts:
                # Build description from OCR
                if len(clean_texts) == 1:
                    return f"Frame showing text: {clean_texts[0]}"
                else:
                    main_text = clean_texts[0]
                    return f"Frame showing {main_text} with additional interface elements"
    except Exception as e:
        logger.debug(f"OCR fallback failed: {e}")
    
    # Last resort - but more informative than generic text
    return "Video frame showing visual content with text and interface elements"


def _extract_objects_from_description(description: str) -> List[str]:
    """
    Extract objects from description.
    Enhanced to detect more meaningful objects from business/tech videos.
    """
    desc_lower = description.lower()
    
    # Expanded object detection for business/tech videos
    business_objects = {
        # People
        "person": ["person", "people", "man", "woman", "speaker", "presenter"],
        "audience": ["audience", "crowd", "viewers"],
        
        # Tech/Business
        "screen": ["screen", "monitor", "display"],
        "laptop": ["laptop", "computer", "macbook"],
        "phone": ["phone", "mobile", "smartphone", "iphone"],
        "tablet": ["tablet", "ipad"],
        "dashboard": ["dashboard", "interface", "ui", "panel"],
        "chart": ["chart", "graph", "analytics", "metrics", "statistics"],
        "diagram": ["diagram", "flowchart", "visualization"],
        
        # Business environment
        "office": ["office", "workspace", "desk"],
        "meeting": ["meeting", "conference", "presentation"],
        "stage": ["stage", "podium", "platform"],
        
        # Documents/Media
        "document": ["document", "paper", "report"],
        "logo": ["logo", "brand", "icon"],
        "text": ["text", "writing", "caption", "label"],
    }
    
    detected = []
    for obj_name, keywords in business_objects.items():
        if any(kw in desc_lower for kw in keywords):
            detected.append(obj_name)
    
    # If nothing detected, try to infer from description structure
    if not detected:
        if any(word in desc_lower for word in ["showing", "displaying", "featuring"]):
            detected.append("interface")
        else:
            detected.append("content")
    
    return detected if detected else ["visual_content"]


def _extract_objects_from_enhanced_description(description: str) -> List[str]:
    """Extract objects from enhanced fallback descriptions"""
    return _extract_objects_from_description(description)
