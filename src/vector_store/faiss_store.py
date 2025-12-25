"""
FAISS-based vector store for document chunks.
"""

import os
import pickle
from pathlib import Path
from typing import List, Dict, Optional, Tuple
import numpy as np
import faiss
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class FAISSStore:
    """FAISS-based vector store for storing and retrieving document chunks."""
    
    def __init__(self, store_path: str = "data/vector_store", dimension: int = 384):
        """
        Initialize FAISS store.
        
        Args:
            store_path: Directory path for storing the index and metadata
            dimension: Dimension of embeddings
        """
        self.store_path = Path(store_path)
        self.store_path.mkdir(parents=True, exist_ok=True)
        
        self.dimension = dimension
        self.index_path = self.store_path / "index.faiss"
        self.metadata_path = self.store_path / "metadata.pkl"
        
        # Initialize FAISS index (L2 distance)
        self.index = faiss.IndexFlatL2(dimension)
        self.metadata: List[Dict] = []
        
        # Load existing index if it exists
        self._load()
    
    def add_chunks(self, chunks: List[Dict], embeddings: np.ndarray):
        """
        Add chunks with their embeddings to the store.
        
        Args:
            chunks: List of chunk dictionaries with content and metadata
            embeddings: numpy array of embeddings (n_chunks, dimension)
        """
        if len(chunks) != len(embeddings):
            raise ValueError("Number of chunks must match number of embeddings")
        
        # Normalize embeddings for cosine similarity (using L2 index with normalized vectors)
        faiss.normalize_L2(embeddings)
        
        # Add to FAISS index
        self.index.add(embeddings.astype('float32'))
        
        # Store metadata
        for chunk in chunks:
            self.metadata.append({
                'content': chunk['content'],
                'document_name': chunk['document_name'],
                'page_number': chunk['page_number'],
                'paragraph_id': chunk['paragraph_id'],
                'chunk_index': chunk.get('chunk_index', 0),
                'jurisdiction': chunk.get('jurisdiction'),
                'effective_date': chunk.get('effective_date'),
                'effective_date_int': chunk.get('effective_date_int'),
                'document_type': chunk.get('document_type'),
                'policy_type': chunk.get('policy_type'),
                'risk_category': chunk.get('risk_category')
            })
        
        logger.info(f"Added {len(chunks)} chunks to vector store. Total: {self.index.ntotal}")
        self._save()
    
    def search(
        self,
        query_embedding: np.ndarray,
        k: int = 5,
        metadata_filters: Optional[Dict] = None
    ) -> List[Dict]:
        """
        Search for similar chunks.
        
        Args:
            query_embedding: Query embedding vector
            k: Number of results to return
            metadata_filters: Optional filters for metadata (jurisdiction, effective_date, etc.)
            
        Returns:
            List of result dictionaries with:
            - 'content': chunk content
            - 'metadata': chunk metadata
            - 'distance': L2 distance (lower is more similar)
            - 'relevance_score': normalized relevance score (0-1, higher is better)
        """
        if self.index.ntotal == 0:
            return []
        
        # Normalize query embedding
        query_embedding = query_embedding.astype('float32').reshape(1, -1)
        faiss.normalize_L2(query_embedding)
        
        # Search
        k = min(k, self.index.ntotal)
        distances, indices = self.index.search(query_embedding, k * 2)  # Get more to filter
        
        results = []
        for i, (distance, idx) in enumerate(zip(distances[0], indices[0])):
            if idx == -1:  # Invalid index
                continue
            
            chunk_metadata = self.metadata[idx].copy()
            
            # Apply metadata filters
            if metadata_filters:
                if not self._matches_filters(chunk_metadata, metadata_filters):
                    continue
            
            # Convert distance to relevance score (0-1, higher is better)
            # L2 distance on normalized vectors approximates cosine distance
            # Cosine similarity = 1 - (distance^2 / 2)
            relevance_score = max(0, 1 - (distance / 2))
            
            results.append({
                'content': chunk_metadata.pop('content'),
                'metadata': chunk_metadata,
                'distance': float(distance),
                'relevance_score': float(relevance_score)
            })
            
            if len(results) >= k:
                break
        
        return results
    
    def _matches_filters(self, metadata: Dict, filters: Dict) -> bool:
        """Check if metadata matches the given filters."""
        for key, value in filters.items():
            if value is None:
                continue
            
            metadata_value = metadata.get(key)
            
            if metadata_value is None:
                # If filter requires a value but metadata doesn't have it, skip
                continue

            # Date range filtering: document effective_date must be on/before case date
            if key == 'effective_date' and isinstance(value, str) and isinstance(metadata_value, str):
                try:
                    case_date = datetime.fromisoformat(value)
                    doc_date = datetime.fromisoformat(metadata_value)
                    if doc_date > case_date:
                        return False
                except Exception:
                    # If dates are not parseable, fall back to exact match
                    if metadata_value != value:
                        return False
                continue
            
            # Exact match for strings
            if isinstance(value, str):
                if metadata_value != value:
                    return False
        
        return True
    
    def _save(self):
        """Save index and metadata to disk."""
        try:
            faiss.write_index(self.index, str(self.index_path))
            with open(self.metadata_path, 'wb') as f:
                pickle.dump(self.metadata, f)
            logger.info(f"Saved vector store to {self.store_path}")
        except Exception as e:
            logger.error(f"Error saving vector store: {str(e)}")
    
    def _load(self):
        """Load index and metadata from disk."""
        if self.index_path.exists() and self.metadata_path.exists():
            try:
                self.index = faiss.read_index(str(self.index_path))
                with open(self.metadata_path, 'rb') as f:
                    self.metadata = pickle.load(f)
                logger.info(f"Loaded vector store: {self.index.ntotal} chunks")
            except Exception as e:
                logger.warning(f"Error loading vector store: {str(e)}. Starting fresh.")
                self.index = faiss.IndexFlatL2(self.dimension)
                self.metadata = []
    
    def get_stats(self) -> Dict:
        """Get statistics about the vector store."""
        return {
            'total_chunks': self.index.ntotal,
            'dimension': self.dimension,
            'store_path': str(self.store_path)
        }

