"""
Interactive search tool for testing the knowledge retrieval system.
"""

import requests
import json

API_BASE_URL = "http://localhost:8000"

def interactive_search():
    """Interactive search interface."""
    print("\n" + "="*70)
    print("INTERACTIVE KNOWLEDGE SEARCH")
    print("="*70)
    print("\nEnter case information to search for relevant knowledge:")
    print("(Press Enter to use default values or type 'quit' to exit)\n")
    
    # Get user input
    claim_type = input("Claim Type (flood_insurance, property_insurance, etc.) [flood_insurance]: ").strip() or "flood_insurance"
    if claim_type.lower() == 'quit':
        return
    
    jurisdiction = input("Jurisdiction/State (e.g., CA, NY) [CA]: ").strip() or "CA"
    if jurisdiction.lower() == 'quit':
        return
    
    case_stage = input("Case Stage (initial_review, adjustment, appeal) [initial_review]: ").strip() or "initial_review"
    if case_stage.lower() == 'quit':
        return
    
    risk_category = input("Risk Category (high, medium, low) [high]: ").strip() or "high"
    if risk_category.lower() == 'quit':
        return
    
    policy_date = input("Policy Effective Date (YYYY-MM-DD) [2023-06-01]: ").strip() or "2023-06-01"
    if policy_date.lower() == 'quit':
        return
    
    max_results = input("Max Results [5]: ").strip() or "5"
    if max_results.lower() == 'quit':
        return
    
    # Build case data
    case_data = {
        "claim_type": claim_type,
        "jurisdiction": jurisdiction,
        "case_stage": case_stage,
        "risk_category": risk_category,
        "policy_effective_date": policy_date
    }
    
    print(f"\n{'='*70}")
    print("SEARCHING...")
    print(f"{'='*70}")
    print(f"\nCase Context:")
    print(json.dumps(case_data, indent=2))
    
    try:
        response = requests.post(
            f"{API_BASE_URL}/get-contextual-knowledge",
            json={
                "case_data": case_data,
                "max_results": int(max_results)
            },
            timeout=60
        )
        
        if response.status_code == 200:
            result = response.json()
            
            print(f"\n{'='*70}")
            print("SEARCH RESULTS")
            print(f"{'='*70}")
            
            print(f"\nSUMMARY:")
            print("-" * 70)
            print(result['summary'])
            
            print(f"\n\nCITATIONS ({len(result['citations'])} found):")
            print("-" * 70)
            
            for i, citation in enumerate(result['citations'], 1):
                print(f"\n[{i}] {citation['document']}")
                print(f"    Page: {citation['page']} | Paragraph ID: {citation['paragraph_id']}")
                print(f"    Relevance Score: {citation['relevance_score']:.3f}")
                if citation.get('excerpt'):
                    excerpt = citation['excerpt']
                    # Show first 300 chars
                    if len(excerpt) > 300:
                        excerpt = excerpt[:300] + "..."
                    print(f"\n    Excerpt:")
                    print(f"    {excerpt}")
            
            print(f"\n{'='*70}")
            print(f"Total chunks retrieved: {result['retrieved_chunks']}")
            print(f"{'='*70}\n")
            
        else:
            print(f"\nERROR: Status {response.status_code}")
            print(response.text)
            
    except requests.exceptions.ConnectionError:
        print("\nERROR: Cannot connect to API server.")
        print("Make sure the server is running: uvicorn src.api.main:app --reload --port 8000")
    except Exception as e:
        print(f"\nERROR: {str(e)}")

def main():
    """Main function."""
    try:
        # Check if server is running
        response = requests.get(f"{API_BASE_URL}/health", timeout=5)
        if response.status_code != 200:
            print("ERROR: Server is not responding correctly.")
            return
    except requests.exceptions.ConnectionError:
        print("ERROR: Cannot connect to API server.")
        print("Please start the server first:")
        print("  uvicorn src.api.main:app --reload --port 8000")
        return
    
    while True:
        interactive_search()
        again = input("\nSearch again? (y/n): ").strip().lower()
        if again != 'y':
            break
    
    print("\nThank you for using the Knowledge Retrieval System!")

if __name__ == "__main__":
    main()



