"""
Test script to search for specific information in the knowledge base.
"""

import requests
import json

API_BASE_URL = "http://localhost:8000"

def test_search(case_data, description):
    """Test a search query."""
    print(f"\n{'='*70}")
    print(f"SEARCH TEST: {description}")
    print(f"{'='*70}")
    print(f"\nSearching for case context:")
    print(json.dumps(case_data, indent=2))
    
    try:
        response = requests.post(
            f"{API_BASE_URL}/get-contextual-knowledge",
            json={
                "case_data": case_data,
                "max_results": 5
            },
            timeout=60
        )
        
        if response.status_code == 200:
            result = response.json()
            
            print(f"\n{'='*70}")
            print("SEARCH RESULTS")
            print(f"{'='*70}")
            print(f"\nSummary:")
            print("-" * 70)
            print(result['summary'])
            
            print(f"\n\nFound {len(result['citations'])} relevant citations:")
            print("-" * 70)
            
            for i, citation in enumerate(result['citations'], 1):
                print(f"\n[{i}] {citation['document']}")
                print(f"    Page: {citation['page']} | Paragraph: {citation['paragraph_id']}")
                print(f"    Relevance: {citation['relevance_score']:.3f}")
                if citation.get('excerpt'):
                    excerpt = citation['excerpt']
                    # Show first 200 chars
                    if len(excerpt) > 200:
                        excerpt = excerpt[:200] + "..."
                    print(f"    Excerpt: {excerpt}")
            
            return True
        else:
            print(f"ERROR: Status {response.status_code}")
            print(response.text)
            return False
            
    except Exception as e:
        print(f"ERROR: {str(e)}")
        return False

def main():
    """Run search tests."""
    print("\n" + "="*70)
    print("KNOWLEDGE RETRIEVAL SYSTEM - SEARCH TESTS")
    print("="*70)
    
    # Test 1: Search for high-risk flood insurance procedures
    test_search(
        {
            "claim_type": "flood_insurance",
            "jurisdiction": "CA",
            "case_stage": "initial_review",
            "risk_category": "high",
            "policy_effective_date": "2023-06-01"
        },
        "High-Risk Flood Insurance - Initial Review Procedures"
    )
    
    # Test 2: Search for documentation requirements
    test_search(
        {
            "claim_type": "flood_insurance",
            "jurisdiction": "CA",
            "case_stage": "initial_review",
            "risk_category": "high",
            "policy_effective_date": "2023-06-01"
        },
        "Documentation Requirements for High-Risk Claims"
    )
    
    # Test 3: Search for California regulations
    test_search(
        {
            "claim_type": "property_insurance",
            "jurisdiction": "CA",
            "case_stage": "initial_review",
            "risk_category": "medium",
            "policy_effective_date": "2023-03-15"
        },
        "California Insurance Regulations"
    )
    
    # Test 4: Search for appeal process
    test_search(
        {
            "claim_type": "flood_insurance",
            "jurisdiction": "CA",
            "case_stage": "appeal",
            "risk_category": "high",
            "policy_effective_date": "2023-01-01"
        },
        "Appeal Process Information"
    )
    
    print(f"\n{'='*70}")
    print("ALL SEARCH TESTS COMPLETE")
    print(f"{'='*70}\n")

if __name__ == "__main__":
    main()



