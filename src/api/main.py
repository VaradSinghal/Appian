"""
FastAPI main application for the Knowledge Retrieval System.
"""

import os
import logging
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from .models import (
    IngestDocumentRequest,
    IngestDocumentResponse,
    GetContextualKnowledgeRequest,
    GetContextualKnowledgeResponse,
    Citation
)

# Import core components
from ..ingestion import DocumentParser, DocumentChunker, MetadataExtractor
from ..vector_store import EmbeddingGenerator, create_vector_store
from ..retrieval import ContextRetriever
from ..rag import RAGResponseGenerator

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Intelligent Just-in-Time Knowledge Retrieval System",
    description="API for context-aware knowledge retrieval for Appian case management",
    version="0.1.0"
)

# CORS middleware for Appian integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify Appian domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize global components
embedding_model_type = os.getenv("EMBEDDING_MODEL", "sentence-transformers")
embedding_generator = EmbeddingGenerator(model_type=embedding_model_type)
vector_store = create_vector_store(embedding_generator)
context_retriever = ContextRetriever(vector_store, embedding_generator)
rag_generator = RAGResponseGenerator(model=os.getenv("LLM_MODEL", "gpt-4"))


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Intelligent Just-in-Time Knowledge Retrieval System API",
        "version": "0.1.0",
        "endpoints": {
            "ingest": "/ingest-documents",
            "retrieve": "/get-contextual-knowledge",
            "health": "/health",
            "stats": "/stats"
        }
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy"}


@app.get("/stats")
async def stats():
    """Get vector store statistics."""
    return vector_store.get_stats()


@app.post("/ingest-documents", response_model=IngestDocumentResponse)
async def ingest_documents(request: IngestDocumentRequest):
    """
    Ingest a document into the knowledge base.
    
    Processes the document, chunks it, generates embeddings, and stores in vector database.
    """
    try:
        # Parse document
        parser = DocumentParser()
        pages = parser.parse(request.document_path)
        
        if not pages:
            raise HTTPException(status_code=400, detail="Document is empty or could not be parsed")
        
        # Chunk pages
        chunk_size = int(os.getenv("CHUNK_SIZE", "500"))
        chunk_overlap = int(os.getenv("CHUNK_OVERLAP", "50"))
        chunker = DocumentChunker(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
        chunks = chunker.chunk_pages(pages)
        
        # Extract metadata
        metadata_extractor = MetadataExtractor()
        enriched_chunks = []
        for chunk in chunks:
            metadata = metadata_extractor.extract(chunk, request.metadata)
            enriched_chunk = {**chunk, **metadata}
            enriched_chunks.append(enriched_chunk)
        
        # Generate embeddings
        chunk_texts = [chunk['content'] for chunk in enriched_chunks]
        embeddings = embedding_generator.generate(chunk_texts)
        
        # Store in vector database
        vector_store.add_chunks(enriched_chunks, embeddings)
        
        # Generate document ID (simple hash of document name)
        import hashlib
        document_id = hashlib.md5(request.document_path.encode()).hexdigest()[:12]
        
        logger.info(f"Ingested document: {request.document_path}, created {len(chunks)} chunks")
        
        return IngestDocumentResponse(
            status="success",
            chunks_created=len(chunks),
            document_id=document_id
        )
    
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=f"Document not found: {str(e)}")
    except Exception as e:
        logger.error(f"Error ingesting document: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error ingesting document: {str(e)}")


@app.post("/get-contextual-knowledge", response_model=GetContextualKnowledgeResponse)
async def get_contextual_knowledge(request: GetContextualKnowledgeRequest):
    """
    Retrieve contextual knowledge based on case data.
    
    Uses case context to retrieve relevant documents and generate a summary with citations.
    """
    try:
        # Convert case_data to dict
        case_data = request.case_data.dict(exclude_none=True)
        
        # Retrieve relevant chunks
        retrieved_chunks = context_retriever.retrieve(
            case_data=case_data,
            max_results=request.max_results
        )
        
        if not retrieved_chunks:
            return GetContextualKnowledgeResponse(
                summary="No relevant documents found for the given case context.",
                citations=[],
                retrieved_chunks=0
            )
        
        # Generate RAG response
        response = rag_generator.generate(
            retrieved_chunks=retrieved_chunks,
            case_context=case_data
        )
        
        # Convert citations to Pydantic models
        citations = [
            Citation(
                document=citation['document'],
                page=citation['page'],
                paragraph_id=citation['paragraph_id'],
                relevance_score=citation.get('relevance_score', 0.0),
                excerpt=citation.get('excerpt')
            )
            for citation in response['citations']
        ]
        
        return GetContextualKnowledgeResponse(
            summary=response['summary'],
            citations=citations,
            retrieved_chunks=response['retrieved_chunks']
        )
    
    except Exception as e:
        logger.error(f"Error retrieving contextual knowledge: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving contextual knowledge: {str(e)}"
        )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)



