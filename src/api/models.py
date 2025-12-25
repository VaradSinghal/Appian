"""
Pydantic models for API requests and responses.
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict


class CaseData(BaseModel):
    """Case context data model."""
    claim_type: Optional[str] = Field(None, description="Type of claim (e.g., flood_insurance)")
    jurisdiction: Optional[str] = Field(None, description="Jurisdiction/state code (e.g., CA)")
    case_stage: Optional[str] = Field(None, description="Current stage of the case")
    risk_category: Optional[str] = Field(None, description="Risk category (e.g., high, medium, low)")
    policy_effective_date: Optional[str] = Field(None, description="Policy effective date (YYYY-MM-DD)")


class IngestDocumentRequest(BaseModel):
    """Request model for document ingestion."""
    document_path: str = Field(..., description="Path to the document file")
    metadata: Optional[Dict[str, str]] = Field(
        default_factory=dict,
        description="Document metadata (jurisdiction, effective_date, document_type, etc.)"
    )


class IngestDocumentResponse(BaseModel):
    """Response model for document ingestion."""
    status: str
    chunks_created: int
    document_id: str


class GetContextualKnowledgeRequest(BaseModel):
    """Request model for contextual knowledge retrieval."""
    case_data: CaseData = Field(..., description="Case context data")
    max_results: int = Field(5, ge=1, le=20, description="Maximum number of results to return")


class Citation(BaseModel):
    """Citation model."""
    document: str = Field(..., description="Document name")
    page: int = Field(..., description="Page number")
    paragraph_id: int = Field(..., description="Paragraph ID")
    relevance_score: float = Field(..., description="Relevance score (0-1)")
    excerpt: Optional[str] = Field(None, description="Excerpt from the document")


class GetContextualKnowledgeResponse(BaseModel):
    """Response model for contextual knowledge retrieval."""
    summary: str = Field(..., description="Generated summary")
    citations: List[Citation] = Field(..., description="List of citations")
    retrieved_chunks: int = Field(..., description="Number of chunks retrieved")




