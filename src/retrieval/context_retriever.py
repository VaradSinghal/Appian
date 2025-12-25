"""
Context-aware retrieval engine.
"""

from typing import Dict, List, Any
import numpy as np
from ..vector_store.embeddings import EmbeddingGenerator
from .metadata_filter import MetadataFilter
import logging

logger = logging.getLogger(__name__)


class ContextRetriever:
    """Retrieves relevant chunks based on case context."""
    
    def __init__(self, vector_store: Any, embedding_generator: EmbeddingGenerator):
        """
        Initialize context retriever.
        
        Args:
            vector_store: Vector store instance (FAISSStore or PineconeStore)
            embedding_generator: Embedding generator instance
        """
        self.vector_store = vector_store
        self.embedding_generator = embedding_generator
        self.metadata_filter = MetadataFilter()
    
    def retrieve(self, case_data: Dict, max_results: int = 5) -> List[Dict]:
        """
        Retrieve relevant chunks based on case context.
        
        Args:
            case_data: Dictionary with case context:
                - claim_type
                - jurisdiction
                - case_stage
                - risk_category
                - policy_effective_date
            max_results: Maximum number of results to return
            
        Returns:
            List of relevant chunks with metadata and relevance scores
        """
        # Build query from case context
        query_text = self._build_query_from_context(case_data)
        
        # Generate query embedding
        query_embedding = self.embedding_generator.generate_single(query_text)
        
        # Build metadata filters
        metadata_filters = self.metadata_filter.build_filters(case_data)
        
        # Search vector store
        results = self.vector_store.search(
            query_embedding=query_embedding,
            k=max_results,
            metadata_filters=metadata_filters
        )
        
        logger.info(f"Retrieved {len(results)} chunks for case context")
        return results
    
    def _build_query_from_context(self, case_data: Dict) -> str:
        """
        Build a semantic query from case context.
        
        This creates a natural language query that captures the case context
        for semantic search.
        """
        parts = []
        
        if case_data.get('claim_type'):
            parts.append(f"claim type: {case_data['claim_type']}")
        
        if case_data.get('case_stage'):
            parts.append(f"case stage: {case_data['case_stage']}")
        
        if case_data.get('risk_category'):
            parts.append(f"risk category: {case_data['risk_category']}")
        
        if case_data.get('jurisdiction'):
            parts.append(f"jurisdiction: {case_data['jurisdiction']}")
        
        # Build a natural query
        query = " ".join(parts)
        
        # Add context about what we're looking for
        if not query:
            query = "insurance policy regulations and procedures"
        else:
            query = f"insurance policy regulations and procedures for {query}"
        
        return query



