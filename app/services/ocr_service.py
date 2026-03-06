import re
import easyocr
import os
from app.utils.logger import logger

# Indian license plate regex pattern
# Examples: KA01AB1234, MH02CD5678, DL2CBB7323, UP14COM3456
INDIAN_PLATE_PATTERN = re.compile(r'[A-Z]{2}\d{1,2}[A-Z]{0,3}\d{1,4}')

# Initialize EasyOCR reader once (lazy-loaded on first call)
_reader = None

def _get_reader():
    global _reader
    if _reader is None:
        logger.info("Initializing EasyOCR reader (first-time download of models may take a minute)...")
        _reader = easyocr.Reader(['en'], gpu=False)
        logger.info("EasyOCR reader initialized.")
    return _reader


class OCRService:
    @staticmethod
    def extract_and_normalize_plate(image_path: str, provided_hint: str = "") -> str:
        """
        Extracts license plate text from an image using EasyOCR.
        If provided_hint is given, it looks for the text block that is most similar to the hint
        to overcome common OCR errors (I/1, O/0, S/5).
        Returns normalized plate string, or empty string if no valid plate detected.
        """
        try:
            if not os.path.exists(image_path):
                logger.warning(f"Image not found at path for OCR: {image_path}")
                return ""

            reader = _get_reader()
            
            # Run EasyOCR on the image
            results = reader.readtext(image_path, detail=1, paragraph=False)
            
            if not results:
                logger.info("EasyOCR found no text in the image.")
                return ""
            
            # Log all detected text blocks
            all_texts = [(text, conf) for (_, text, conf) in results]
            logger.info(f"EasyOCR detected {len(all_texts)} text blocks: {all_texts}")
            
            # 1. Fuzzy Match against Hint First (overcomes I/1, O/0 issues)
            provided_clean = re.sub(r'[^A-Z0-9]', '', provided_hint.upper())
            if provided_clean:
                best_match_text = None
                best_match_score = 0.0
                
                for _, text, conf in results:
                    clean_text = re.sub(r'[^A-Z0-9]', '', text.upper())
                    if not clean_text: continue
                    
                    score = OCRService.compute_plate_similarity(clean_text, provided_clean)
                    if score > best_match_score:
                        best_match_score = score
                        best_match_text = clean_text
                
                # If we found a block that is very similar to the hint, trust it over regex
                if best_match_score >= 0.70:
                    logger.info(f"Fuzzy hint match found: '{best_match_text}' with score {best_match_score:.2f} against '{provided_clean}'")
                    return best_match_text
            
            # 2. Concatenate all text and normalize (try regex)
            raw_text = " ".join([text for (_, text, _) in results])
            normalized = re.sub(r'[^a-zA-Z0-9]', '', raw_text).upper()
            
            # Try to find an Indian plate pattern (pick longest match)
            all_matches = INDIAN_PLATE_PATTERN.findall(normalized)
            if all_matches:
                plate = max(all_matches, key=len)  # longest match = most complete plate
                logger.info(f"EasyOCR detected valid Indian plate via regex: {plate}")
                return plate
            
            # 3. If no regex match and no hint match, return the highest-confidence alphanumeric text block
            best = max(results, key=lambda x: x[2])  # highest confidence
            best_text = re.sub(r'[^a-zA-Z0-9]', '', best[1]).upper()
            if len(best_text) >= 4:
                logger.info(f"No Indian plate pattern found. Best OCR text: '{best_text}' (conf={best[2]:.2f})")
                return best_text
            
            logger.info(f"No valid plate-like text found. Raw normalized: '{normalized[:40]}'")
            return ""

        except Exception as e:
            logger.error(f"EasyOCR failed for {image_path}: {e}")
            return ""

    @staticmethod
    def compute_plate_similarity(detected: str, provided: str) -> float:
        """
        Computes character-level similarity between detected and provided plate.
        Returns a score between 0.0 and 1.0.
        """
        if not detected or not provided:
            return 0.0

        from difflib import SequenceMatcher
        import re

        # Mapping of commonly confused characters in OCR
        confusion_map = str.maketrans('IOSZB', '10528')

        # Clean, uppercase, and apply confusion mapping to both strings
        d = re.sub(r'[^A-Z0-9]', '', detected.upper()).translate(confusion_map)
        p = re.sub(r'[^A-Z0-9]', '', provided.upper()).translate(confusion_map)

        # Exact match or substring
        if d == p or d in p or p in d:
            return 1.0

        # Sequence alignment ratio
        return round(SequenceMatcher(None, d, p).ratio(), 2)
