import os
from PIL import Image
from app.utils.logger import logger

# Local Image Captioning model (downloaded on first use, ~900MB)
_processor = None
_model = None

class VisionService:
    @staticmethod
    def _init_model():
        """Pre-load the BLIP model at startup so first request is fast."""
        global _processor, _model
        if _model is None:
            logger.info("Loading local BLIP Image Captioning model (Salesforce/blip-image-captioning-base)...")
            from transformers import BlipProcessor, BlipForConditionalGeneration
            _processor = BlipProcessor.from_pretrained("Salesforce/blip-image-captioning-base")
            _model = BlipForConditionalGeneration.from_pretrained("Salesforce/blip-image-captioning-base")
            logger.info("Local BLIP model loaded successfully.")

    @staticmethod
    def analyze_image_for_damage(image_path: str) -> list[str]:
        """
        Runs BLIP Image Captioning locally to extract a description of the image.
        Returns a list containing the caption text.
        """
        global _processor, _model

        if not os.path.exists(image_path):
            logger.warning(f"Image not found at {image_path}.")
            return ["No image found"]

        try:
            # Ensure model is loaded
            if _model is None:
                VisionService._init_model()

            logger.info(f"Running local BLIP captioning on {image_path}...")
            raw_image = Image.open(image_path).convert('RGB')
            
            # Force BLIP to focus on the damage by providing a prompt prefix
            prompt = "a photo of a car showing damage to the"
            inputs = _processor(raw_image, text=prompt, return_tensors="pt")

            out = _model.generate(**inputs, max_new_tokens=50)
            caption = _processor.decode(out[0], skip_special_tokens=True)
            
            logger.info(f"Local BLIP Caption: '{caption}'")
            return [caption]

        except Exception as e:
            logger.error(f"Local BLIP analysis failed for {image_path}: {e}")
            return ["analysis_failed"]
