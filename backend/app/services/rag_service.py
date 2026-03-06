"""
RAG (Retrieval-Augmented Generation) service for pulling relevant use cases
before generating email pitches and outreach content.
"""
from typing import List, Dict, Any, Optional
from app.services.vector_store import vector_store
from app.services.ollama_service import ollama_service


class RAGService:
    """Retrieval-Augmented Generation service for context-aware content generation."""
    
    def retrieve_relevant_use_cases(
        self,
        company_context: str,
        industry: str,
        service_types: Optional[List[str]] = None,
        limit: int = 3,
    ) -> List[Dict[str, Any]]:
        """
        Retrieve relevant use cases and case studies for a company/industry.
        This is the 'Retrieval' part of RAG.
        """
        # Build search query from company context and service types
        query_parts = [company_context]
        if service_types:
            query_parts.extend(service_types)
        query = " ".join(query_parts)
        
        # Search vector store for relevant use cases
        use_cases = vector_store.search(
            query=query,
            industry=industry,
            limit=limit * 2,  # Get more, then filter
        )
        
        # Prioritize case studies if available, then use cases
        case_studies = [uc for uc in use_cases if uc.get("use_case_type") == "case_study"]
        regular_use_cases = [uc for uc in use_cases if uc.get("use_case_type") == "use_case"]
        
        # Return mix: prefer case studies, then use cases
        results = (case_studies[:limit] + regular_use_cases[:limit])[:limit]
        
        print(f"[RAGService] Retrieved {len(results)} relevant use cases for {industry}")
        return results
    
    def format_use_cases_for_prompt(self, use_cases: List[Dict[str, Any]]) -> str:
        """Format retrieved use cases into a prompt-friendly string."""
        if not use_cases:
            return "No specific use cases available. Use general AI consulting value propositions."
        
        formatted = []
        for uc in use_cases:
            uc_type = uc.get("use_case_type", "use_case")
            title = uc.get("title", "")
            desc = uc.get("description", "")
            metrics = uc.get("metrics", "")
            
            if uc_type == "case_study":
                formatted.append(f"Case Study: {title}\n{desc}\nResults: {metrics}")
            else:
                formatted.append(f"Use Case: {title}\n{desc}\n{metrics if metrics else ''}")
        
        return "\n\n".join(formatted)
    
    def generate_with_rag(
        self,
        base_prompt: str,
        company_context: str,
        industry: str,
        service_types: Optional[List[str]] = None,
    ) -> str:
        """
        Generate content using RAG: retrieve relevant use cases, then generate with context.
        This combines 'Retrieval' + 'Augmented Generation'.
        """
        # Step 1: Retrieve relevant use cases
        use_cases = self.retrieve_relevant_use_cases(
            company_context=company_context,
            industry=industry,
            service_types=service_types,
            limit=3,
        )
        
        # Step 2: Format retrieved context
        use_cases_context = self.format_use_cases_for_prompt(use_cases)
        
        # Step 3: Augment the prompt with retrieved context
        augmented_prompt = f"""{base_prompt}

RELEVANT USE CASES & CASE STUDIES (for reference and inspiration):
{use_cases_context}

When writing, you may reference these use cases to make your pitch more concrete and credible.
Focus on similar outcomes and implementation approaches that would apply to this company.
"""
        
        # Step 4: Generate with augmented context
        result = ollama_service.generate_text(augmented_prompt, max_tokens=800)
        return result


# Global singleton instance
rag_service = RAGService()
