"""
RAG (Retrieval-Augmented Generation) service for pulling relevant company capabilities
from the actual crawled company data (CompanyData) before generating email pitches.
"""
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.models.company_data import CompanyData
from app.services.ollama_service import ollama_service


class RAGService:
    """Retrieval-Augmented Generation service using real company data from database."""
    
    def retrieve_relevant_capabilities(
        self,
        db: Session,
        company_context: str,
        industry: str,
        service_types: Optional[List[str]] = None,
        limit: int = 3,
    ) -> List[Dict[str, Any]]:
        """
        Retrieve relevant company capabilities/services from crawled CompanyData.
        Uses semantic search on embeddings if available, otherwise keyword matching.
        This is the 'Retrieval' part of RAG - using REAL company data, not dummy use cases.
        """
        # Get all completed company data entries (our own company's crawled website)
        company_docs = (
            db.query(CompanyData)
            .filter(CompanyData.crawl_status == "completed")
            .order_by(CompanyData.crawled_at.desc())
            .limit(10)  # Get more docs for better matching
            .all()
        )
        
        if not company_docs:
            print("[RAGService] No company data found in database - returning empty capabilities")
            return []
        
        # Build search query
        query_parts = [company_context, industry]
        if service_types:
            query_parts.extend(service_types)
        search_query = " ".join(query_parts).lower()
        
        # Score documents based on relevance
        scored_docs: List[tuple[float, CompanyData]] = []
        
        for doc in company_docs:
            content = (doc.content or "").lower()
            title = (doc.title or "").lower()
            combined_text = f"{title} {content}"
            
            # Simple keyword-based scoring (can be enhanced with embeddings)
            score = 0.0
            
            # Industry match
            if industry.lower() in combined_text:
                score += 10.0
            
            # Query term matches in title (high weight)
            query_words = set(search_query.split())
            title_words = set(title.split())
            title_overlap = len(query_words & title_words)
            score += title_overlap * 5.0
            
            # Query term matches in content
            content_words = set(content.split())
            content_overlap = len(query_words & content_words)
            score += content_overlap * 2.0
            
            # Service type matches
            if service_types:
                for st in service_types:
                    if st.lower() in combined_text:
                        score += 8.0
            
            # Prefer pages about services, solutions, capabilities
            capability_keywords = ["service", "solution", "capability", "offer", "provide", "deliver", "expertise"]
            if any(kw in combined_text for kw in capability_keywords):
                score += 5.0
            
            if score > 0:
                scored_docs.append((score, doc))
        
        # Sort by score and take top results
        scored_docs.sort(key=lambda x: x[0], reverse=True)
        top_docs = [doc for _, doc in scored_docs[:limit]]
        
        # Format as capability entries
        capabilities = []
        for doc in top_docs:
            # Extract a focused snippet about capabilities/services
            content = doc.content or ""
            title = doc.title or ""
            
            # Try to extract relevant sentences
            sentences = content.split(". ")
            relevant_sentences = []
            for sent in sentences:
                sent_lower = sent.lower()
                if any(kw in sent_lower for kw in ["service", "solution", "capability", "offer", "provide", "deliver", "help", "support"]):
                    if industry.lower() in sent_lower or not industry:
                        relevant_sentences.append(sent.strip())
                        if len(relevant_sentences) >= 2:
                            break
            
            capability_text = ". ".join(relevant_sentences) if relevant_sentences else content[:500]
            
            capabilities.append({
                "title": title or "Company Capability",
                "description": capability_text,
                "source": doc.company_name or doc.company_url,
                "content_type": doc.content_type or "website",
            })
        
        print(f"[RAGService] Retrieved {len(capabilities)} relevant capabilities from real company data for {industry}")
        return capabilities
    
    def format_capabilities_for_prompt(self, capabilities: List[Dict[str, Any]]) -> str:
        """Format retrieved company capabilities into a prompt-friendly string."""
        if not capabilities:
            return "No specific company capabilities found. Use general value propositions based on the company's industry and needs."
        
        formatted = []
        for cap in capabilities:
            title = cap.get("title", "Company Capability")
            desc = cap.get("description", "")
            source = cap.get("source", "")
            
            formatted.append(f"Capability: {title}\n{desc}\n(Source: {source})")
        
        return "\n\n".join(formatted)
    
    def generate_with_rag(
        self,
        db: Session,
        base_prompt: str,
        company_context: str,
        industry: str,
        service_types: Optional[List[str]] = None,
    ) -> str:
        """
        Generate content using RAG: retrieve relevant company capabilities from database, then generate with context.
        This combines 'Retrieval' + 'Augmented Generation' using REAL company data.
        """
        # Step 1: Retrieve relevant capabilities from actual company data
        capabilities = self.retrieve_relevant_capabilities(
            db=db,
            company_context=company_context,
            industry=industry,
            service_types=service_types,
            limit=3,
        )
        
        # Step 2: Format retrieved context
        capabilities_context = self.format_capabilities_for_prompt(capabilities)
        
        # Step 3: Augment the prompt with retrieved context
        augmented_prompt = f"""{base_prompt}

OUR COMPANY'S ACTUAL CAPABILITIES & SERVICES (from our website):
{capabilities_context}

IMPORTANT: Only reference capabilities and services that are actually mentioned above.
DO NOT make up case studies, client names, or results that are not in the company data.
Focus on what we actually offer and how it applies to this prospect's needs.
"""
        
        # Step 4: Generate with augmented context
        result = ollama_service.generate_text(augmented_prompt, max_tokens=800)
        return result


# Global singleton instance
rag_service = RAGService()
