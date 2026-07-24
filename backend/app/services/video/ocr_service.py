from pathlib import Path
from typing import List
import re
import logging

logger = logging.getLogger(__name__)

try:
    import easyocr
except ImportError:
    easyocr = None
    logger.warning("easyocr not available")

try:
    from paddleocr import PaddleOCR
except ImportError:
    PaddleOCR = None
    logger.warning("PaddleOCR not available")


def extract_text_from_frames(frames: List[Path]) -> List[str]:
    """
    Extract text from video frames using OCR.
    CRITICAL: Clean and deduplicate OCR results before returning.
    """
    if not frames:
        return []

    raw_texts = []
    
    if easyocr is not None:
        logger.info(f"Using EasyOCR to extract text from {len(frames)} frames")
        raw_texts = _extract_with_easyocr(frames)
    elif PaddleOCR is not None:
        logger.info(f"Using PaddleOCR to extract text from {len(frames)} frames")
        raw_texts = _extract_with_paddle(frames)
    else:
        logger.warning("No OCR library available - text extraction skipped")
        return []

    # CRITICAL: Clean OCR garbage before returning
    cleaned_texts = _clean_ocr_results(raw_texts)
    
    logger.info(f"OCR extracted {len(raw_texts)} raw texts → {len(cleaned_texts)} clean texts")
    return cleaned_texts


def _clean_ocr_results(raw_texts: List[str]) -> List[str]:
    """
    Clean OCR garbage - THIS IS CRITICAL FOR CAPTION QUALITY
    
    Common OCR issues:
    - Duplicates: "FastSales99" appears 10 times
    - Noise: "Peydanisal1ekkors", "FostSoles9o"
    - Fragments: Single letters/numbers
    - Formatting: "@", "|", "===", "---"
    """
    if not raw_texts:
        return []
    
    cleaned = []
    seen = set()
    
    for text in raw_texts:
        if not text or not isinstance(text, str):
            continue
            
        # Basic cleaning
        text = text.strip()
        
        # Skip if too short or too long
        if len(text) < 2 or len(text) > 100:
            continue
        
        # Skip obvious garbage patterns
        if _is_ocr_garbage(text):
            continue
        
        # Normalize case for deduplication
        text_lower = text.lower()
        
        # Skip duplicates
        if text_lower in seen:
            continue
        
        seen.add(text_lower)
        cleaned.append(text)
    
    # Sort by length (longer = more informative)
    cleaned.sort(key=len, reverse=True)
    
    # Limit to top 20 most informative texts
    return cleaned[:20]


def _is_ocr_garbage(text: str) -> bool:
    """
    Detect OCR garbage that should be filtered out.
    Returns True if text is likely noise.
    """
    # Skip formatting characters
    formatting_chars = ['@', '|', '===', '---', '___', '***', '+++', '»', '«', '°']
    if any(char in text for char in formatting_chars):
        return True
    
    # Skip if mostly numbers
    digit_count = sum(c.isdigit() for c in text)
    if digit_count / len(text) > 0.7:
        return True
    
    # Skip if mostly punctuation
    punct_count = sum(not c.isalnum() and not c.isspace() for c in text)
    if punct_count / len(text) > 0.5:
        return True
    
    # Skip if no vowels (likely OCR error)
    vowels = 'aeiouAEIOU'
    if not any(v in text for v in vowels):
        return True
    
    # Skip if too many consecutive consonants (OCR noise)
    if re.search(r'[bcdfghjklmnpqrstvwxyzBCDFGHJKLMNPQRSTVWXYZ]{6,}', text):
        return True
    
    # Skip common OCR artifacts
    ocr_noise = ['oo', 'OO', 'I1', 'Il', '0O']
    if text in ocr_noise:
        return True
    
    return False


def _extract_with_easyocr(frames: List[Path]) -> List[str]:
    try:
        reader = easyocr.Reader(["en"], gpu=False)
        text_results = []
        
        for idx, frame in enumerate(frames):
            logger.debug(f"OCR processing frame {idx+1}/{len(frames)}")
            results = reader.readtext(str(frame), detail=0)
            text_results.extend([item.strip() for item in results if item and item.strip()])
        
        return text_results
    except Exception as e:
        logger.error(f"EasyOCR extraction failed: {e}")
        return []


def _extract_with_paddle(frames: List[Path]) -> List[str]:
    try:
        reader = PaddleOCR(use_angle_cls=False, lang="en")
        text_results = []
        
        for idx, frame in enumerate(frames):
            logger.debug(f"OCR processing frame {idx+1}/{len(frames)}")
            result = reader.ocr(str(frame), cls=False)
            
            if result:
                for line in result:
                    if line and len(line) > 1 and line[1]:
                        text_results.append(str(line[1][0]).strip())
        
        return text_results
    except Exception as e:
        logger.error(f"PaddleOCR extraction failed: {e}")
        return []
