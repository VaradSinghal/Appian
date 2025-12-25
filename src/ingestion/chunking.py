"""
Document chunking logic for splitting documents into coherent chunks.
"""

import os
from typing import List, Dict
import tiktoken
import logging

logger = logging.getLogger(__name__)


class DocumentChunker:
    """Splits documents into small, logically coherent chunks."""
    
    def __init__(self, chunk_size: int = 500, chunk_overlap: int = 50):
        """
        Initialize chunker.
        
        Args:
            chunk_size: Target number of tokens per chunk
            chunk_overlap: Number of tokens to overlap between chunks
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        # Use cl100k_base encoding (used by GPT models)
        try:
            self.encoding = tiktoken.get_encoding("cl100k_base")
        except:
            # Fallback to approximate token counting
            self.encoding = None
            logger.warning("tiktoken encoding not available, using approximate token counting")
    
    def chunk_pages(self, pages: List[Dict]) -> List[Dict]:
        """
        Chunk pages into smaller segments.
        
        Args:
            pages: List of page dictionaries with 'page_number', 'content', 'document_name'
            
        Returns:
            List of chunk dictionaries with:
            - 'content': chunk text
            - 'document_name': source document
            - 'page_number': source page
            - 'paragraph_id': unique paragraph identifier
            - 'chunk_index': index within the page
        """
        chunks = []
        chunk_id = 0
        
        for page in pages:
            page_chunks = self._chunk_text(
                text=page['content'],
                document_name=page['document_name'],
                page_number=page['page_number']
            )
            
            for chunk_index, chunk_text in enumerate(page_chunks):
                chunks.append({
                    'content': chunk_text,
                    'document_name': page['document_name'],
                    'page_number': page['page_number'],
                    'paragraph_id': chunk_id,
                    'chunk_index': chunk_index
                })
                chunk_id += 1
        
        logger.info(f"Created {len(chunks)} chunks from {len(pages)} pages")
        return chunks
    
    def _chunk_text(self, text: str, document_name: str, page_number: int) -> List[str]:
        """
        Split text into chunks based on token count.
        
        Uses sentence boundaries when possible to maintain coherence.
        """
        if not text.strip():
            return []
        
        # Split by sentences first (simple approach)
        sentences = self._split_sentences(text)
        
        chunks = []
        current_chunk = []
        current_tokens = 0
        
        for sentence in sentences:
            sentence_tokens = self._count_tokens(sentence)
            
            # If adding this sentence would exceed chunk size, finalize current chunk
            if current_tokens + sentence_tokens > self.chunk_size and current_chunk:
                chunks.append(' '.join(current_chunk))
                # Start new chunk with overlap
                overlap_sentences = self._get_overlap_sentences(current_chunk)
                current_chunk = overlap_sentences + [sentence]
                current_tokens = sum(self._count_tokens(s) for s in current_chunk)
            else:
                current_chunk.append(sentence)
                current_tokens += sentence_tokens
        
        # Add final chunk
        if current_chunk:
            chunks.append(' '.join(current_chunk))
        
        # If no chunks created (very short text), return the whole text
        if not chunks:
            chunks = [text]
        
        return chunks
    
    def _split_sentences(self, text: str) -> List[str]:
        """Split text into sentences (simple approach)."""
        import re
        # Split on sentence endings, keeping the punctuation
        sentences = re.split(r'([.!?]+\s+)', text)
        # Recombine sentences with their punctuation
        result = []
        for i in range(0, len(sentences) - 1, 2):
            if i + 1 < len(sentences):
                result.append(sentences[i] + sentences[i + 1])
            else:
                result.append(sentences[i])
        # Filter out empty strings
        return [s.strip() for s in result if s.strip()]
    
    def _count_tokens(self, text: str) -> int:
        """Count tokens in text."""
        if self.encoding:
            return len(self.encoding.encode(text))
        else:
            # Approximate: ~4 characters per token
            return len(text) // 4
    
    def _get_overlap_sentences(self, sentences: List[str]) -> List[str]:
        """Get last N sentences for overlap based on token count."""
        overlap_tokens = 0
        overlap_sentences = []
        
        # Start from the end and work backwards
        for sentence in reversed(sentences):
            sentence_tokens = self._count_tokens(sentence)
            if overlap_tokens + sentence_tokens <= self.chunk_overlap:
                overlap_sentences.insert(0, sentence)
                overlap_tokens += sentence_tokens
            else:
                break
        
        return overlap_sentences




