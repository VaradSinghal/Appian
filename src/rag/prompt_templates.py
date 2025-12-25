"""
Prompt templates for RAG generation.
"""


class PromptTemplates:
    """Templates for LLM prompts in RAG system."""
    
    @staticmethod
    def get_rag_prompt(retrieved_chunks: list, case_context: dict) -> str:
        """
        Generate prompt for RAG response generation.
        
        Args:
            retrieved_chunks: List of retrieved chunk dictionaries
            case_context: Case data dictionary
            
        Returns:
            Formatted prompt string
        """
        # Format retrieved chunks with citations
        chunks_text = ""
        for i, chunk in enumerate(retrieved_chunks, 1):
            metadata = chunk['metadata']
            chunks_text += f"""
[Document {i}]
Source: {metadata['document_name']}
Page: {metadata['page_number']}
Paragraph ID: {metadata['paragraph_id']}
Content: {chunk['content']}

"""
        
        # Format case context
        context_parts = []
        if case_context.get('claim_type'):
            context_parts.append(f"Claim Type: {case_context['claim_type']}")
        if case_context.get('jurisdiction'):
            context_parts.append(f"Jurisdiction: {case_context['jurisdiction']}")
        if case_context.get('case_stage'):
            context_parts.append(f"Case Stage: {case_context['case_stage']}")
        if case_context.get('risk_category'):
            context_parts.append(f"Risk Category: {case_context['risk_category']}")
        
        case_context_text = "\n".join(context_parts)
        
        prompt = f"""You are a knowledge assistant helping with case management. Based on the provided case context and retrieved documents, provide a helpful summary and identify the most relevant information.

CASE CONTEXT:
{case_context_text}

RETRIEVED DOCUMENTS:
{chunks_text}

INSTRUCTIONS:
1. Provide a concise summary (2-3 sentences) of the most relevant information for this case.
2. Base your response STRICTLY on the retrieved documents above. Do NOT add information that is not present in the retrieved documents.
3. For each piece of information you reference, you MUST cite the exact source using the format:
   - Document: [document_name]
   - Page: [page_number]
   - Paragraph ID: [paragraph_id]

4. If the retrieved documents do not contain relevant information for the case, state that clearly.
5. Do not make up or infer information that is not explicitly stated in the retrieved documents.

RESPONSE FORMAT:
Provide your response in the following JSON format:
{{
  "summary": "Your summary here",
  "citations": [
    {{
      "document": "document_name.pdf",
      "page": 12,
      "paragraph_id": 3,
      "excerpt": "relevant excerpt from the document"
    }}
  ]
}}

Now provide your response:"""
        
        return prompt




