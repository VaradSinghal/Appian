# System Architecture

## Overview

The Intelligent Just-in-Time Knowledge Retrieval System is designed as a modular, API-first architecture that integrates seamlessly with Appian case management systems.

## Component Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Appian Case Management                    │
│  (Case Data: claim_type, jurisdiction, case_stage, etc.)     │
└──────────────────────┬──────────────────────────────────────┘
                       │ HTTP POST
                       ▼
┌─────────────────────────────────────────────────────────────┐
│                    FastAPI REST API                         │
│  - /ingest-documents                                         │
│  - /get-contextual-knowledge                                 │
│  - /health, /stats                                           │
└──────────────┬───────────────────────┬──────────────────────┘
               │                       │
               ▼                       ▼
    ┌──────────────────┐    ┌──────────────────────┐
    │  Document        │    │  Context Retriever    │
    │  Ingestion       │    │  + Metadata Filter   │
    │  Pipeline        │    └──────────┬────────────┘
    └────────┬─────────┘              │
             │                        │
             ▼                        ▼
    ┌──────────────────┐    ┌──────────────────────┐
    │  Document Parser │    │  Vector Store        │
    │  + Chunker       │    │  (FAISS)             │
    │  + Metadata      │    └──────────┬────────────┘
    └────────┬─────────┘              │
             │                        │
             ▼                        ▼
    ┌──────────────────┐    ┌──────────────────────┐
    │  Embedding       │    │  RAG Generator        │
    │  Generator       │    │  (OpenAI GPT-4)      │
    └──────────────────┘    └──────────────────────┘
```

## Data Flow

### Document Ingestion Flow

1. **Document Input**: PDF or text file with optional metadata
2. **Parsing**: DocumentParser extracts text page-by-page
3. **Chunking**: DocumentChunker splits into ~500 token chunks with overlap
4. **Metadata Extraction**: MetadataExtractor enriches chunks with metadata
5. **Embedding Generation**: EmbeddingGenerator creates vector embeddings
6. **Storage**: FAISSStore stores embeddings and metadata

### Knowledge Retrieval Flow

1. **Case Context Input**: Structured case data (claim_type, jurisdiction, etc.)
2. **Query Construction**: ContextRetriever builds semantic query from context
3. **Metadata Filtering**: MetadataFilter creates filters (jurisdiction, date, etc.)
4. **Vector Search**: FAISSStore performs semantic similarity search with filters
5. **RAG Generation**: RAGResponseGenerator creates summary with citations
6. **Response**: JSON response with summary and verifiable citations

## Key Design Decisions

### 1. Local Embeddings by Default
- Uses `sentence-transformers` (all-MiniLM-L6-v2) for local, cost-free embeddings
- Can be configured to use OpenAI embeddings for production

### 2. FAISS for Vector Storage
- Local, file-based storage suitable for prototyping
- Easy to migrate to managed vector databases (Pinecone, Weaviate) for production

### 3. Strict Citation Requirements
- Every response includes document name, page number, paragraph ID
- LLM prompts explicitly forbid hallucination
- Citations are validated against retrieved chunks

### 4. Metadata-First Filtering
- Filters by jurisdiction, date, policy type before semantic search
- Reduces irrelevant results and improves accuracy
- Supports compliance requirements

### 5. Modular Architecture
- Each component is independently testable
- Easy to swap implementations (e.g., different embedding models)
- Clear separation of concerns

## Scalability Considerations

### Current Prototype
- Single-process FastAPI server
- Local FAISS index (in-memory + disk)
- Synchronous processing

### Production Enhancements
- **Vector Database**: Migrate to Pinecone/Weaviate for distributed storage
- **Caching**: Add Redis for frequently accessed case contexts
- **Async Processing**: Use Celery for document ingestion
- **Load Balancing**: Multiple API instances behind load balancer
- **Monitoring**: Add logging, metrics, and tracing

## Security Considerations

1. **API Authentication**: Add API keys or OAuth for production
2. **Input Validation**: Pydantic models validate all inputs
3. **CORS**: Configured for Appian domain (currently open for development)
4. **Data Privacy**: Ensure sensitive case data is handled appropriately
5. **Rate Limiting**: Add rate limiting to prevent abuse

## Testing Strategy

1. **Unit Tests**: Test each component independently
2. **Integration Tests**: Test API endpoints with sample data
3. **End-to-End Tests**: Test full ingestion → retrieval flow
4. **Sample Documents**: Provided test documents for validation

## Deployment

### Development
- Local FastAPI server
- Local FAISS index
- Local embeddings

### Production
- Containerized (Docker)
- Managed vector database
- Cloud embeddings (optional)
- API gateway for routing
- Monitoring and alerting




