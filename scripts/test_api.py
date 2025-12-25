"""
Script to test the API endpoints.
"""

import requests
import json
from pathlib import Path

API_BASE_URL = "http://localhost:8000"


def test_health():
    """Test health endpoint."""
    print("Testing /health endpoint...")
    response = requests.get(f"{API_BASE_URL}/health")
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}\n")


def test_stats():
    """Test stats endpoint."""
    print("Testing /stats endpoint...")
    response = requests.get(f"{API_BASE_URL}/stats")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}\n")


def test_ingest_document():
    """Test document ingestion."""
    print("Testing /ingest-documents endpoint...")
    
    # Use a sample document
    sample_doc = Path(__file__).parent.parent / "tests" / "sample_documents" / "sample_policy.txt"
    
    if not sample_doc.exists():
        print(f"Sample document not found: {sample_doc}")
        return
    
    request_data = {
        "document_path": str(sample_doc),
        "metadata": {
            "jurisdiction": "CA",
            "effective_date": "2023-01-01",
            "document_type": "policy",
            "policy_type": "flood_policy"
        }
    }
    
    response = requests.post(
        f"{API_BASE_URL}/ingest-documents",
        json=request_data
    )
    
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}\n")


def test_get_contextual_knowledge():
    """Test contextual knowledge retrieval."""
    print("Testing /get-contextual-knowledge endpoint...")
    
    request_data = {
        "case_data": {
            "claim_type": "flood_insurance",
            "jurisdiction": "CA",
            "case_stage": "initial_review",
            "risk_category": "high",
            "policy_effective_date": "2023-06-01"
        },
        "max_results": 5
    }
    
    response = requests.post(
        f"{API_BASE_URL}/get-contextual-knowledge",
        json=request_data
    )
    
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        print(f"Response: {json.dumps(response.json(), indent=2)}\n")
    else:
        print(f"Error: {response.text}\n")


if __name__ == "__main__":
    print("="*50)
    print("API Testing Script")
    print("="*50)
    print(f"API Base URL: {API_BASE_URL}\n")
    
    try:
        test_health()
        test_stats()
        # test_ingest_document()  # Uncomment if you want to test ingestion
        test_get_contextual_knowledge()
    except requests.exceptions.ConnectionError:
        print("Error: Could not connect to API. Make sure the server is running:")
        print("  uvicorn src.api.main:app --reload --port 8000")
    except Exception as e:
        print(f"Error: {str(e)}")




