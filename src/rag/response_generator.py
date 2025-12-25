"""
RAG response generator with strict citation requirements.
"""

import os
import json
from typing import Dict, List
import openai
import logging

logger = logging.getLogger(__name__)


class RAGResponseGenerator:
    """Generates RAG responses with verifiable citations."""
    
    def __init__(self, model: str = "gpt-4"):
        """
        Initialize RAG response generator.
        
        Args:
            model: OpenAI model name (default: gpt-4)
        """
        self.model = model
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY environment variable is required")
        self.client = openai.OpenAI(api_key=api_key)
    
    def generate(
        self,
        retrieved_chunks: List[Dict],
        case_context: Dict
    ) -> Dict:
        """
        Generate RAG response with citations.
        
        Args:
            retrieved_chunks: List of retrieved chunks with metadata
            case_context: Case data dictionary
            
        Returns:
            Dictionary with:
            - summary: Generated summary
            - citations: List of citation dictionaries
            - retrieved_chunks: Number of chunks used
        """
        if not retrieved_chunks:
            return {
                "summary": "No relevant documents found for the given case context.",
                "citations": [],
                "retrieved_chunks": 0
            }
        
        from .prompt_templates import PromptTemplates
        
        # Build prompt
        prompt = PromptTemplates.get_rag_prompt(retrieved_chunks, case_context)
        
        try:
            # Call OpenAI API
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a precise knowledge assistant. You must only use information from the provided documents and always cite your sources accurately."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.1,  # Low temperature for factual accuracy
                response_format={"type": "json_object"}  # Force JSON response
            )
            
            # Parse response
            response_text = response.choices[0].message.content
            response_data = json.loads(response_text)
            
            # Validate and enrich citations with relevance scores
            citations = self._enrich_citations(
                response_data.get('citations', []),
                retrieved_chunks
            )
            
            return {
                "summary": response_data.get('summary', ''),
                "citations": citations,
                "retrieved_chunks": len(retrieved_chunks)
            }
            
        except json.JSONDecodeError as e:
            logger.error(f"Error parsing JSON response: {str(e)}")
            # Fallback: extract citations from chunks
            return self._generate_fallback_response(retrieved_chunks, case_context)
        
        except Exception as e:
            logger.error(f"Error generating RAG response: {str(e)}")
            return self._generate_fallback_response(retrieved_chunks, case_context)
    
    def _enrich_citations(
        self,
        citations: List[Dict],
        retrieved_chunks: List[Dict]
    ) -> List[Dict]:
        """Enrich citations with relevance scores and ensure accuracy."""
        enriched = []
        
        # Create a lookup map for chunks by document/page/paragraph
        chunk_map = {}
        for chunk in retrieved_chunks:
            metadata = chunk['metadata']
            key = (
                metadata['document_name'],
                metadata['page_number'],
                metadata['paragraph_id']
            )
            chunk_map[key] = chunk
        
        for citation in citations:
            key = (
                citation.get('document'),
                citation.get('page'),
                citation.get('paragraph_id')
            )
            
            if key in chunk_map:
                chunk = chunk_map[key]
                enriched.append({
                    "document": chunk['metadata']['document_name'],
                    "page": chunk['metadata']['page_number'],
                    "paragraph_id": chunk['metadata']['paragraph_id'],
                    "relevance_score": chunk.get('relevance_score', 0.0),
                    "excerpt": citation.get('excerpt', chunk['content'][:200])
                })
        
        return enriched
    
    def _generate_fallback_response(
        self,
        retrieved_chunks: List[Dict],
        case_context: Dict
    ) -> Dict:
        """Generate a fallback response when LLM fails."""
        # Simple summary from top chunk
        top_chunk = retrieved_chunks[0] if retrieved_chunks else None
        
        if not top_chunk:
            return {
                "summary": "No relevant documents found.",
                "citations": [],
                "retrieved_chunks": 0
            }
        
        summary = f"Based on the case context, relevant information has been found in {top_chunk['metadata']['document_name']}."
        
        citations = []
        for chunk in retrieved_chunks[:5]:  # Top 5 chunks
            citations.append({
                "document": chunk['metadata']['document_name'],
                "page": chunk['metadata']['page_number'],
                "paragraph_id": chunk['metadata']['paragraph_id'],
                "relevance_score": chunk.get('relevance_score', 0.0),
                "excerpt": chunk['content'][:200] + "..."
            })
        
        return {
            "summary": summary,
            "citations": citations,
            "retrieved_chunks": len(retrieved_chunks)
        }




