"""
Document parser for PDF and text files.
"""

import os
from typing import Dict, List, Optional
from pathlib import Path
import PyPDF2
import logging

logger = logging.getLogger(__name__)


class DocumentParser:
    """Parses PDF and text documents into structured content with page tracking."""
    
    def __init__(self):
        self.supported_extensions = {'.pdf', '.txt', '.md'}
    
    def parse(self, file_path: str) -> List[Dict]:
        """
        Parse a document into pages with content and metadata.
        
        Args:
            file_path: Path to the document file
            
        Returns:
            List of dictionaries with keys: 'page_number', 'content', 'document_name'
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"Document not found: {file_path}")
        
        extension = file_path.suffix.lower()
        
        if extension not in self.supported_extensions:
            raise ValueError(f"Unsupported file type: {extension}")
        
        document_name = file_path.name
        
        if extension == '.pdf':
            return self._parse_pdf(file_path, document_name)
        elif extension in {'.txt', '.md'}:
            return self._parse_text(file_path, document_name)
    
    def _parse_pdf(self, file_path: Path, document_name: str) -> List[Dict]:
        """Parse PDF file page by page."""
        pages = []
        
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                
                for page_num, page in enumerate(pdf_reader.pages, start=1):
                    content = page.extract_text()
                    if content.strip():  # Only add non-empty pages
                        pages.append({
                            'page_number': page_num,
                            'content': content,
                            'document_name': document_name
                        })
                
                logger.info(f"Parsed {len(pages)} pages from {document_name}")
                return pages
                
        except Exception as e:
            logger.error(f"Error parsing PDF {file_path}: {str(e)}")
            raise
    
    def _parse_text(self, file_path: Path, document_name: str) -> List[Dict]:
        """Parse text file (treats entire file as page 1)."""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                content = file.read()
                
                if content.strip():
                    return [{
                        'page_number': 1,
                        'content': content,
                        'document_name': document_name
                    }]
                else:
                    return []
                    
        except Exception as e:
            logger.error(f"Error parsing text file {file_path}: {str(e)}")
            raise




