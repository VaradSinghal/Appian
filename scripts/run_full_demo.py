"""
Complete end-to-end demonstration of the Knowledge Retrieval System.
"""

import requests
import json
import time
from pathlib import Path

API_BASE_URL = "http://localhost:8000"

def print_section(title):
    """Print a formatted section header."""
    print("\n" + "="*70)
    print(f"  {title}")
    print("="*70)

def test_health():
    """Test health endpoint."""
    print_section("1. Health Check")
    try:
        response = requests.get(f"{API_BASE_URL}/health")
        print(f"Status: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        return response.status_code == 200
    except Exception as e:
        print(f"ERROR: {str(e)}")
        return False

def test_stats():
    """Test stats endpoint."""
    print_section("2. Vector Store Statistics")
    try:
        response = requests.get(f"{API_BASE_URL}/stats")
        print(f"Status: {response.status_code}")
        stats = response.json()
        print(f"Total Chunks: {stats['total_chunks']}")
        print(f"Embedding Dimension: {stats['dimension']}")
        print(f"Store Path: {stats['store_path']}")
        return True
    except Exception as e:
        print(f"ERROR: {str(e)}")
        return False

def test_contextual_knowledge(case_data):
    """Test contextual knowledge retrieval."""
    print_section("3. Contextual Knowledge Retrieval")
    print(f"\nCase Context:")
    print(json.dumps(case_data, indent=2))
    
    try:
        response = requests.post(
            f"{API_BASE_URL}/get-contextual-knowledge",
            json={
                "case_data": case_data,
                "max_results": 5
            },
            timeout=60  # Longer timeout for RAG generation
        )
        
        print(f"\nStatus: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"\n{'='*70}")
            print("SUMMARY:")
            print(f"{'='*70}")
            print(result['summary'])
            
            print(f"\n{'='*70}")
            print(f"CITATIONS ({len(result['citations'])} found):")
            print(f"{'='*70}")
            for i, citation in enumerate(result['citations'], 1):
                print(f"\n[{i}] Document: {citation['document']}")
                print(f"    Page: {citation['page']}")
                print(f"    Paragraph ID: {citation['paragraph_id']}")
                print(f"    Relevance Score: {citation['relevance_score']:.3f}")
                if citation.get('excerpt'):
                    excerpt = citation['excerpt'][:150] + "..." if len(citation['excerpt']) > 150 else citation['excerpt']
                    print(f"    Excerpt: {excerpt}")
            
            return True
        else:
            print(f"ERROR: {response.text}")
            return False
            
    except Exception as e:
        print(f"ERROR: {str(e)}")
        return False

def test_multiple_scenarios():
    """Test multiple case scenarios."""
    print_section("4. Testing Multiple Case Scenarios")
    
    scenarios = [
        {
            "name": "High-Risk Flood Insurance Claim",
            "case_data": {
                "claim_type": "flood_insurance",
                "jurisdiction": "CA",
                "case_stage": "initial_review",
                "risk_category": "high",
                "policy_effective_date": "2023-06-01"
            }
        },
        {
            "name": "Medium-Risk Property Claim",
            "case_data": {
                "claim_type": "property_insurance",
                "jurisdiction": "CA",
                "case_stage": "initial_review",
                "risk_category": "medium",
                "policy_effective_date": "2023-03-15"
            }
        },
        {
            "name": "Low-Risk Claim - Different Stage",
            "case_data": {
                "claim_type": "flood_insurance",
                "jurisdiction": "CA",
                "case_stage": "adjustment",
                "risk_category": "low",
                "policy_effective_date": "2023-01-01"
            }
        }
    ]
    
    for scenario in scenarios:
        print(f"\n{'-'*70}")
        print(f"Scenario: {scenario['name']}")
        print(f"{'-'*70}")
        test_contextual_knowledge(scenario['case_data'])
        time.sleep(1)  # Brief pause between requests

def main():
    """Run the complete demonstration."""
    print("\n" + "="*70)
    print("  INTELLIGENT JUST-IN-TIME KNOWLEDGE RETRIEVAL SYSTEM")
    print("  Complete End-to-End Demonstration")
    print("="*70)
    
    # Check if server is running
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=10)
        if response.status_code != 200:
            print("\nERROR: Server is not responding correctly.")
            return
    except (requests.exceptions.ConnectionError, requests.exceptions.ReadTimeout):
        print("\nERROR: Cannot connect to API server or server is not responding.")
        print("Please make sure the server is running:")
        print("  uvicorn src.api.main:app --reload --port 8000")
        return
    
    # Run tests
    if not test_health():
        return
    
    if not test_stats():
        return
    
    # Test main functionality
    test_contextual_knowledge({
        "claim_type": "flood_insurance",
        "jurisdiction": "CA",
        "case_stage": "initial_review",
        "risk_category": "high",
        "policy_effective_date": "2023-06-01"
    })
    
    # Test multiple scenarios
    test_multiple_scenarios()
    
    print_section("Demo Complete")
    print("\nSystem is fully operational and ready for Appian integration!")
    print(f"\nAPI Documentation: {API_BASE_URL}/docs")
    print(f"ReDoc Documentation: {API_BASE_URL}/redoc")

if __name__ == "__main__":
    main()

