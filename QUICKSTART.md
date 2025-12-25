# Quick Start Guide

## Prerequisites

- Python 3.8 or higher
- OpenAI API key (for RAG generation)

## Setup

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Set up environment variables**:
   ```bash
   cp .env.example .env
   # Edit .env and add your OPENAI_API_KEY
   ```

3. **Ingest sample documents** (optional):
   ```bash
   python scripts/ingest_sample_documents.py
   ```

## Running the API

Start the FastAPI server:
```bash
uvicorn src.api.main:app --reload --port 8000
```

The API will be available at `http://localhost:8000`

## Testing

### Using curl

**Health check**:
```bash
curl http://localhost:8000/health
```

**Get contextual knowledge**:
```bash
curl -X POST "http://localhost:8000/get-contextual-knowledge" \
  -H "Content-Type: application/json" \
  -d @examples/sample_request.json
```

### Using Python script

```bash
python scripts/test_api.py
```

## Example Usage

### 1. Ingest a Document

```python
import requests

response = requests.post(
    "http://localhost:8000/ingest-documents",
    json={
        "document_path": "data/documents/policy.pdf",
        "metadata": {
            "jurisdiction": "CA",
            "effective_date": "2023-01-01",
            "document_type": "policy"
        }
    }
)
```

### 2. Retrieve Contextual Knowledge

```python
import requests

response = requests.post(
    "http://localhost:8000/get-contextual-knowledge",
    json={
        "case_data": {
            "claim_type": "flood_insurance",
            "jurisdiction": "CA",
            "case_stage": "initial_review",
            "risk_category": "high",
            "policy_effective_date": "2023-06-01"
        },
        "max_results": 5
    }
)

result = response.json()
print(result["summary"])
for citation in result["citations"]:
    print(f"- {citation['document']}, Page {citation['page']}")
```

## API Documentation

Once the server is running, visit:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Troubleshooting

1. **"OPENAI_API_KEY not found"**: Make sure you've created `.env` file with your API key
2. **"No relevant documents found"**: Make sure you've ingested documents first
3. **Import errors**: Make sure all dependencies are installed: `pip install -r requirements.txt`




