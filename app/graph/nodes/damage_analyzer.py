import httpx
from app.models.state import ClaimState
from app.services.vision_service import VisionService
from app.utils.logger import logger

OLLAMA_API_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "qwen3:8b"

def _get_ollama_similarity(caption: str, description: str) -> float:
    prompt = f"""
You are an expert AI for an insurance company.
Compare the generated image caption of a damaged vehicle with the user's damage description.
Image Caption: "{caption}"
User Description: "{description}"

Are they describing the same damage or same vehicle part?
Respond ONLY with a single float value between 0.0 and 1.0 representing the semantic match similarity.
0.0 means completely unrelated or contradicting.
1.0 means perfect match or clearly describing the same thing.
Respond with NOTHING ELSE but the number.
"""
    try:
        response = httpx.post(
            OLLAMA_API_URL, 
            json={"model": OLLAMA_MODEL, "prompt": prompt, "stream": False},
            timeout=30.0
        )
        response.raise_for_status()
        result_text = response.json().get("response", "").strip()
        import re
        # Find the first floating point number in case it returned extra text
        match = re.search(r"[-+]?\d*\.\d+|\d+", result_text)
        if match:
            score = float(match.group())
            return min(max(score, 0.0), 1.0)
        return 0.0
    except Exception as e:
        logger.error(f"Ollama similarity check failed: {e}")
        return 0.0

# Keywords indicating the image is a vehicle
VEHICLE_KEYWORDS = {"car", "vehicle", "automobile", "truck", "van", "suv", "minivan",
                    "pickup", "sedan", "hatchback", "bus", "jeep", "motor", "wheel",
                    "bumper", "fender", "hood", "windshield", "tire", "wreck",
                    "crash", "collision", "damage", "dent", "broken", "smash",
                    "exterior", "convertible", "coupe", "wagon", "cab"}


def damage_analyzer(state: ClaimState) -> ClaimState:
    """
    Node: DamageAnalyzer (Phase 2 — BLIP Captioning + LLM)
    Only runs AFTER name + plate have been verified.
    Uses BLIP Image Captioning to describe the image in a sentence, 
    then Ollama LLM to compute semantic similarity with the user's damage description.
    """
    logger.info("---| Entering DamageAnalyzer node (BLIP + LLM) |---")
    image_path = state.get("vehicle_photo_path", "")
    
    # -- 1. BLIP Image Captioning --
    labels = VisionService.analyze_image_for_damage(image_path)
    state["vit_labels"] = labels  # Kept name 'vit_labels' for state compatibility
    caption = labels[0].lower() if labels else ""
    
    description = state.get("damage_description", "").lower()
    
    # -- 2. Semantic Similarity via Ollama --
    raw_bert_score = _get_ollama_similarity(caption, description)
    
    # -- 3. Fallback Validation --
    # Just to be safe, verify the caption actually contained vehicle-related words
    caption_words = set(caption.replace(",", "").replace(".", "").split())
    image_is_vehicle = bool(caption_words & VEHICLE_KEYWORDS)
    
    if not image_is_vehicle:
        logger.warning(f"BLIP Caption '{caption}' does not seem to describe a vehicle.")
        smart_score = min(0.15, raw_bert_score)
    else:
        logger.info(f"BLIP Caption '{caption}' confirms vehicle presence. Raw BERT score: {raw_bert_score:.2f}")
        # The raw score is now trustworthy
        smart_score = raw_bert_score
    
    state["cross_match_score"] = round(smart_score, 2)
        
    logger.info(
        f"Damage analysis: Caption='{caption}', RawBERT={raw_bert_score:.2f}, FinalScore={smart_score:.2f}"
    )
    
    return state
