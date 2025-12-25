"""
Embedding generation with support for multiple providers.
"""

import os
from typing import List, Optional
import numpy as np
from sentence_transformers import SentenceTransformer
import logging

logger = logging.getLogger(__name__)


class EmbeddingGenerator:
    """Generates embeddings for text using configurable models."""
    
    def __init__(self, model_type: str = "sentence-transformers", model_name: Optional[str] = None):
        """
        Initialize embedding generator.
        
        Args:
            model_type: "sentence-transformers" or "openai"
            model_name: Specific model name (optional, uses defaults if not provided)
        """
        self.model_type = model_type
        self.model = None
        self.model_name = model_name
        
        if model_type == "sentence-transformers":
            model_name = model_name or "all-MiniLM-L6-v2"
            logger.info(f"Loading sentence-transformers model: {model_name}")
            self.model = SentenceTransformer(model_name)
        elif model_type == "openai":
            import openai
            self.openai_client = openai.OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
            self.model_name = model_name or "text-embedding-ada-002"
        else:
            raise ValueError(f"Unsupported model_type: {model_type}")
    
    def generate(self, texts: List[str]) -> np.ndarray:
        """
        Generate embeddings for a list of texts.
        
        Args:
            texts: List of text strings
            
        Returns:
            numpy array of shape (n_texts, embedding_dim)
        """
        if not texts:
            return np.array([])
        
        if self.model_type == "sentence-transformers":
            embeddings = self.model.encode(texts, show_progress_bar=False)
            return np.array(embeddings)
        
        elif self.model_type == "openai":
            import openai
            response = self.openai_client.embeddings.create(
                model=self.model_name,
                input=texts
            )
            embeddings = [item.embedding for item in response.data]
            return np.array(embeddings)
    
    def generate_single(self, text: str) -> np.ndarray:
        """Generate embedding for a single text."""
        return self.generate([text])[0]
    
    @property
    def dimension(self) -> int:
        """Get the dimension of embeddings."""
        if self.model_type == "sentence-transformers":
            # all-MiniLM-L6-v2 has 384 dimensions
            return self.model.get_sentence_embedding_dimension()
        elif self.model_type == "openai":
            # text-embedding-ada-002 has 1536 dimensions
            return 1536
        return 384  # default




