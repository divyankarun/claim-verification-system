import os
import docx
import numpy as np
import httpx
from app.utils.logger import logger
from app.services.embedding_service import EmbeddingService

# Local Ollama API
OLLAMA_API_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "qwen3:8b"

class RAGService:
    _chunks = []
    _chunk_embeddings = []
    _is_indexed = False

    @staticmethod
    def _init_qa_model():
        # Using remote Hugging Face API, no local LLM needed!
        pass
                
    @staticmethod
    def _extract_text_from_docx(file_path: str) -> str:
        """Reads text from a .docx file."""
        if not os.path.exists(file_path):
            logger.error(f"Docx file not found: {file_path}")
            return ""
        try:
            doc = docx.Document(file_path)
            full_text = [para.text for para in doc.paragraphs if para.text.strip()]
            return "\n".join(full_text)
        except Exception as e:
            logger.error(f"Failed to read docx: {e}")
            return ""

    @staticmethod
    def _chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
        """Splits large text into smaller overlapping chunks for targeted embedding retrieval."""
        words = text.split()
        chunks = []
        for i in range(0, len(words), chunk_size - overlap):
            chunk = " ".join(words[i:i + chunk_size])
            chunks.append(chunk)
        return chunks

    @staticmethod
    def build_index():
        """Reads the policy docx, chunks it, and builds a local vector index."""
        if RAGService._is_indexed:
            return
            
        logger.info("Building RAG Index from docx...")
        docx_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "insurance_policy_rag.docx")
        
        text = RAGService._extract_text_from_docx(docx_path)
        if not text:
            return
            
        RAGService._chunks = RAGService._chunk_text(text)
        logger.info(f"Created {len(RAGService._chunks)} chunks from document.")
        
        # Calculate embeddings for every chunk using the existing BERT EmbeddingService
        embeddings = []
        for chunk in RAGService._chunks:
            emb = EmbeddingService.get_embedding(chunk)
            embeddings.append(emb)
            
        RAGService._chunk_embeddings = embeddings
        RAGService._is_indexed = True
        logger.info("Local RAG Index generation complete.")
        
    @staticmethod
    def query_policy(question: str) -> str:
        """Finds the most relevant chunk and uses Hugging Face Inference API to answer."""
        RAGService.build_index()
        
        if not RAGService._chunks:
            return "Policy document unavailable or empty."

        # 1. Embed the user question locally
        q_emb = EmbeddingService.get_embedding(question)
        
        # 2. Find closest chunk (Maximum Cosine Similarity)
        similarities = []
        q_norm = np.linalg.norm(q_emb)
        for c_emb in RAGService._chunk_embeddings:
            c_norm = np.linalg.norm(c_emb)
            sim = np.dot(q_emb, c_emb) / (q_norm * c_norm)
            similarities.append(sim)
            
        best_idx = np.argmax(similarities)
        best_context = RAGService._chunks[best_idx]
        
        logger.info(f"RAG Retrieved Context Similarity: {similarities[best_idx]:.2f}")

        # 3. Ask Ollama (qwen3:8b)
        prompt = f"""You are an expert Insurance Policy Agent. Answer the user's question concisely using ONLY the provided policy context snippet. Do not make up information. If the answer is not in the context, say so.
        
Context:
{best_context}

User Question: {question}

Answer:"""

        try:
            logger.info(f"Sending prompt to Ollama ({OLLAMA_MODEL})...")
            response = httpx.post(OLLAMA_API_URL, json={
                "model": OLLAMA_MODEL,
                "prompt": prompt,
                "stream": False
            }, timeout=120.0)
            
            if response.status_code == 200:
                answer = response.json().get("response", "Could not parse Ollama response.")
                logger.info(f"Ollama Answer: '{answer[:50]}...'")
                
                return f"{answer.strip()}\n\n*(Sourced from matching policy clause: \"...{best_context[:100]}...\")*"
            else:
                logger.error(f"Ollama returned {response.status_code}: {response.text}")
                return "Ollama API error. Is it running locally?"
                
        except Exception as e:
            logger.error(f"Ollama Request Failed: {e}")
            return "Failed to connect to local Ollama instance. Run 'ollama serve' first."
