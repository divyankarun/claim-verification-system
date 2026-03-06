from app.models.state import ClaimState
from app.services.ocr_service import OCRService
from app.utils.logger import logger


def vision_analyzer(state: ClaimState) -> ClaimState:
    """
    Node: VisionAnalyzer (Phase 1 — Plate Detection Only)
    Runs OCR on the image to detect the number plate.
    Name + plate are checked BEFORE running expensive ViT/BERT analysis.
    """
    logger.info("---| Entering VisionAnalyzer node (OCR Plate Detection) |---", extra={"extra_data": {"user": state.get("customer_name")}})
    image_path = state.get("vehicle_photo_path", "")
    
    provided_plate = state.get("vehicle_registration_no", "").strip().replace(" ", "").upper()
    
    # -- OCR Registration Plate --
    # Pass provided_plate as a hint to handle common '1'/'I', '0'/'O' misreads
    detected_plate = OCRService.extract_and_normalize_plate(image_path, provided_hint=provided_plate)
    state["detected_plate_text"] = detected_plate
    
    plate_score = OCRService.compute_plate_similarity(detected_plate, provided_plate)
    state["plate_match_score"] = plate_score
    
    if plate_score >= 0.8:
        state["plate_verified"] = True
        logger.info(f"Plate VERIFIED: Detected='{detected_plate}', Provided='{provided_plate}', Score={plate_score}")
    elif not detected_plate:
        state["plate_verified"] = False
        logger.info(f"Plate NOT DETECTED in image. Provided='{provided_plate}'.")
    else:
        state["plate_verified"] = False
        logger.warning(f"Plate MISMATCH: Detected='{detected_plate}', Provided='{provided_plate}', Score={plate_score}")
    
    return state
