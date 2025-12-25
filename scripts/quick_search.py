"""Quick search test."""
import requests
import json

# Search for high-risk flood insurance procedures
case_data = {
    "claim_type": "flood_insurance",
    "jurisdiction": "CA",
    "case_stage": "initial_review",
    "risk_category": "high",
    "policy_effective_date": "2023-06-01"
}

print("="*70)
print("SEARCHING FOR: High-Risk Flood Insurance - Initial Review")
print("="*70)
print("\nCase Context:")
print(json.dumps(case_data, indent=2))

response = requests.post(
    "http://localhost:8000/get-contextual-knowledge",
    json={"case_data": case_data, "max_results": 5},
    timeout=60
)

result = response.json()

print("\n" + "="*70)
print("SEARCH RESULTS")
print("="*70)
print("\nSUMMARY:")
print("-" * 70)
print(result['summary'])

print(f"\n\nFOUND {len(result['citations'])} CITATIONS:")
print("-" * 70)

for i, citation in enumerate(result['citations'], 1):
    print(f"\n[{i}] {citation['document']}")
    print(f"    Page: {citation['page']} | Paragraph: {citation['paragraph_id']}")
    print(f"    Relevance: {citation['relevance_score']:.3f}")
    if citation.get('excerpt'):
        excerpt = citation['excerpt'][:250] + "..." if len(citation['excerpt']) > 250 else citation['excerpt']
        print(f"    {excerpt}")

print("\n" + "="*70)



