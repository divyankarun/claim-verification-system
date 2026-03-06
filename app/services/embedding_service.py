import numpy as np
import os
from app.utils.logger import logger

# Lazy load model to avoid excessive memory usage upon generic imports
_model = None

class EmbeddingService:
    @staticmethod
    def _init_model():
        global _model
        if _model is None:
            logger.info("Initializing local SentenceTransformer model...")
            try:
                from sentence_transformers import SentenceTransformer
                # Use a small, fast local model for testing purposes
                _model = SentenceTransformer('all-MiniLM-L6-v2') 
            except ImportError:
                logger.error("sentence-transformers not installed. Returning dummy embeddings.")
                _model = "DUMMY"
                
    @staticmethod
    def get_embedding(text: str) -> np.ndarray:
        """
        Creates a vector embedding for a given text snippet locally.
        """
        EmbeddingService._init_model()
        
        if _model == "DUMMY":
            # For offline/dummy testing phase without libraries installed
            return np.random.rand(384) 
            
        return _model.encode(text)

    @staticmethod
    def calculate_similarity(desc1: str, desc2: str) -> float:
        """
        Calculates cosine similarity between two text descriptions locally.
        """
        try:
            vec1 = EmbeddingService.get_embedding(desc1)
            vec2 = EmbeddingService.get_embedding(desc2)
            
            # Compute cosine similarity manually without scipy dependency required
            dot_product = np.dot(vec1, vec2)
            norm_a = np.linalg.norm(vec1)
            norm_b = np.linalg.norm(vec2)
            
            return dot_product / (norm_a * norm_b)
        except Exception as e:
            logger.error(f"Embedding calculation failed: {e}")
            return 0.0
