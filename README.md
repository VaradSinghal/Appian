# Intelligent Just-in-Time Knowledge Retrieval System

A prototype system designed to proactively surface relevant policies, regulations, and SOPs to support agents in Appian case management based on active case context.

## Architecture Overview

The system consists of four main components:

1. **Document Ingestion Pipeline**: Processes PDF and text documents, splits them into chunks, extracts metadata, and generates vector embeddings
2. **Vector Store**: FAISS-based local vector database storing document chunks with metadata
3. **Context-Aware Retrieval Engine**: Retrieves relevant chunks using semantic similarity and metadata filtering
4. **RAG Response Generator**: Generates grounded responses with verifiable citations

## Project Structure

```
appian/
├── src/
│   ├── __init__.py
│   ├── ingestion/
│   │   ├── __init__.py
│   │   ├── document_parser.py      # PDF/text parsing
│   │   ├── chunking.py              # Document chunking logic
│   │   └── metadata_extractor.py   # Metadata extraction
│   ├── vector_store/
│   │   ├── __init__.py
│   │   ├── faiss_store.py           # FAISS vector store wrapper
│   │   └── embeddings.py            # Embedding generation
│   ├── retrieval/
│   │   ├── __init__.py
│   │   ├── context_retriever.py     # Context-aware retrieval
│   │   └── metadata_filter.py      # Metadata filtering logic
│   ├── rag/
│   │   ├── __init__.py
│   │   ├── response_generator.py   # RAG with citations
│   │   └── prompt_templates.py     # LLM prompt templates
│   └── api/
│       ├── __init__.py
│       ├── main.py                  # FastAPI application
│       └── models.py                # Pydantic models
├── data/
│   ├── documents/                   # Place documents here for ingestion
│   └── vector_store/                # FAISS index storage
├── tests/
│   └── sample_documents/            # Sample test documents
├── .env.example                     # Environment variables template
├── requirements.txt
└── README.md
```

## Assumptions

1. **Embedding Model**: Uses `sentence-transformers` with `all-MiniLM-L6-v2` model (local, no API costs) by default. Can be configured to use OpenAI/Gemini embeddings.
2. **LLM**: Uses OpenAI GPT-4 for RAG generation. Requires `OPENAI_API_KEY` in environment.
3. **Chunking Strategy**: Documents are split into chunks of ~500 tokens with 50 token overlap for context preservation.
4. **Metadata**: Assumes documents contain metadata in filename or can be extracted (jurisdiction, effective_date, etc.). For production, this would integrate with document management systems.
5. **Vector Store**: FAISS is used for local development. Production would use managed vector databases (Pinecone, Weaviate, etc.).

## Installation

1. **Clone and navigate to the project directory**

2. **Create a virtual environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**:
   ```bash
   cp .env.example .env
   # Edit .env and add your OPENAI_API_KEY
   ```

## Running Locally

### 1. Start the API Server

```bash
uvicorn src.api.main:app --reload --port 8000
```

The API will be available at `http://localhost:8000`

### 2. Ingest Documents

```bash
# Using the API
curl -X POST "http://localhost:8000/ingest-documents" \
  -H "Content-Type: application/json" \
  -d '{
    "document_path": "data/documents/sample_policy.pdf",
    "metadata": {
      "jurisdiction": "CA",
      "effective_date": "2023-01-01",
      "document_type": "policy"
    }
  }'
```

Or use the Python script:
```python
from src.ingestion.document_parser import ingest_document

ingest_document("data/documents/sample_policy.pdf", metadata={...})
```

### 3. Query Contextual Knowledge

```bash
curl -X POST "http://localhost:8000/get-contextual-knowledge" \
  -H "Content-Type: application/json" \
  -d '{
    "case_data": {
      "claim_type": "flood_insurance",
      "jurisdiction": "CA",
      "case_stage": "initial_review",
      "risk_category": "high",
      "policy_effective_date": "2023-06-01"
    },
    "max_results": 5
  }'
```

## Appian Integration

### API Endpoints

#### POST `/ingest-documents`
Ingests a document into the knowledge base.

**Request Body**:
```json
{
  "document_path": "path/to/document.pdf",
  "metadata": {
    "jurisdiction": "CA",
    "effective_date": "2023-01-01",
    "document_type": "policy"
  }
}
```

**Response**:
```json
{
  "status": "success",
  "chunks_created": 42,
  "document_id": "doc_123"
}
```

#### POST `/get-contextual-knowledge`
Retrieves relevant knowledge based on case context.

**Request Body**:
```json
{
  "case_data": {
    "claim_type": "flood_insurance",
    "jurisdiction": "CA",
    "case_stage": "initial_review",
    "risk_category": "high",
    "policy_effective_date": "2023-06-01"
  },
  "max_results": 5
}
```

**Response**:
```json
{
  "summary": "Based on the case context, the following regulations apply...",
  "citations": [
    {
      "document": "FEMA_Flood_Policy_2023.pdf",
      "page": 12,
      "paragraph": 3,
      "relevance_score": 0.89,
      "excerpt": "In cases of high-risk flood zones..."
    }
  ],
  "retrieved_chunks": 5
}
```

### Integration Pattern in Appian

1. **In Appian Process Model**:
   - Capture case data from the active case
   - Call the `/get-contextual-knowledge` endpoint via HTTP Request Smart Service
   - Display the summary and citations in the case interface

2. **Example Appian Expression**:
   ```javascript
   a!httpRequest(
     endpoint: a!httpEndpoint(
       url: "http://your-api-host:8000/get-contextual-knowledge",
       method: "POST"
     ),
     body: a!toJson(
       {
         case_data: {
           claim_type: ri!claimType,
           jurisdiction: ri!jurisdiction,
           case_stage: ri!caseStage,
           risk_category: ri!riskCategory,
           policy_effective_date: ri!policyEffectiveDate
         },
         max_results: 5
       }
     ),
     headers: {
       "Content-Type": "application/json"
     }
   )
   ```

3. **Display in Appian Interface**:
   - Show the `summary` in a rich text field
   - Display `citations` in a grid with links to source documents
   - Highlight relevance scores for transparency

## Key Features

- ✅ **Context-Aware**: No keyword search needed - uses case context automatically
- ✅ **Verifiable Citations**: Every response includes document, page, paragraph references
- ✅ **Metadata Filtering**: Filters by jurisdiction, date, policy type
- ✅ **No Hallucination**: Responses strictly grounded in retrieved content
- ✅ **Auditable**: Full traceability of source documents
- ✅ **Production-Ready API**: RESTful endpoints ready for Appian integration

## Development Notes

- The system uses local embeddings by default to avoid API costs during development
- For production, consider using managed vector databases for scalability
- Document metadata extraction can be enhanced with ML models for automatic extraction
- Consider adding caching for frequently accessed case contexts
- Implement rate limiting and authentication for production deployment

## License

Prototype - Internal Use Only




