"""
Metadata extraction from documents and user-provided metadata.
"""

from typing import Dict, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class MetadataExtractor:
    """Extracts and enriches metadata for document chunks."""
    
    def extract(self, chunk: Dict, document_metadata: Optional[Dict] = None) -> Dict:
        """
        Extract and enrich metadata for a chunk.
        
        Args:
            chunk: Chunk dictionary with content, document_name, page_number, paragraph_id
            document_metadata: Optional document-level metadata (jurisdiction, effective_date, etc.)
            
        Returns:
            Enriched chunk with all metadata fields
        """
        metadata = {
            'document_name': chunk['document_name'],
            'page_number': chunk['page_number'],
            'paragraph_id': chunk['paragraph_id'],
            'chunk_index': chunk.get('chunk_index', 0)
        }
        
        # Add document-level metadata if provided
        if document_metadata:
            metadata.update({
                'jurisdiction': document_metadata.get('jurisdiction'),
                'effective_date': document_metadata.get('effective_date'),
                'document_type': document_metadata.get('document_type'),
                'policy_type': document_metadata.get('policy_type'),
                'risk_category': document_metadata.get('risk_category')
            })
        
        # Try to extract metadata from document name if not provided
        if not metadata.get('jurisdiction'):
            metadata['jurisdiction'] = self._extract_jurisdiction_from_name(chunk['document_name'])
        
        if not metadata.get('effective_date'):
            metadata['effective_date'] = self._extract_date_from_name(chunk['document_name'])

        # Add a numeric date for efficient range filtering in vector DBs (e.g., Pinecone)
        metadata['effective_date_int'] = self._date_to_int(metadata.get('effective_date'))
        
        return metadata

    def _date_to_int(self, date_str: Optional[str]) -> Optional[int]:
        """Convert YYYY-MM-DD to integer YYYYMMDD (or None if not parseable)."""
        if not date_str or not isinstance(date_str, str):
            return None
        try:
            parts = date_str.split("-")
            if len(parts) != 3:
                return None
            yyyy, mm, dd = parts
            return int(yyyy) * 10000 + int(mm) * 100 + int(dd)
        except Exception:
            return None
    
    def _extract_jurisdiction_from_name(self, document_name: str) -> Optional[str]:
        """Try to extract jurisdiction from document name (e.g., 'CA_Policy.pdf' -> 'CA')."""
        import re
        # Common state abbreviations
        state_pattern = r'\b([A-Z]{2})\b'
        match = re.search(state_pattern, document_name)
        if match:
            return match.group(1)
        return None
    
    def _extract_date_from_name(self, document_name: str) -> Optional[str]:
        """Try to extract date from document name (e.g., 'Policy_2023.pdf' -> '2023-01-01')."""
        import re
        # Look for 4-digit year
        year_pattern = r'\b(20\d{2})\b'
        match = re.search(year_pattern, document_name)
        if match:
            year = match.group(1)
            return f"{year}-01-01"  # Default to Jan 1 of that year
        return None



