"""
Vector database service for storing and retrieving industry use cases and case studies.
Uses in-memory embeddings with Ollama for semantic search (RAG-ready).
"""
from typing import List, Dict, Any, Optional
from app.services.ollama_service import ollama_service
import json


class UseCase:
    """Represents an AI use case or case study."""
    def __init__(
        self,
        id: str,
        title: str,
        description: str,
        industry: str,
        use_case_type: str,  # "use_case" or "case_study"
        metrics: Optional[str] = None,
        implementation_details: Optional[str] = None,
    ):
        self.id = id
        self.title = title
        self.description = description
        self.industry = industry
        self.use_case_type = use_case_type
        self.metrics = metrics
        self.implementation_details = implementation_details
        self.embedding: Optional[List[float]] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "industry": self.industry,
            "use_case_type": self.use_case_type,
            "metrics": self.metrics,
            "implementation_details": self.implementation_details,
        }

    def to_text(self) -> str:
        """Convert to searchable text for embedding."""
        parts = [self.title, self.description]
        if self.metrics:
            parts.append(f"Results: {self.metrics}")
        if self.implementation_details:
            parts.append(f"Implementation: {self.implementation_details}")
        return " | ".join(parts)


class VectorStore:
    """In-memory vector store for use cases and case studies with semantic search.
    
    NOTE: This is now deprecated in favor of using real CompanyData from the database.
    The RAG service should query CompanyData directly instead of using dummy use cases.
    """
    
    def __init__(self):
        self.use_cases: List[UseCase] = []
        # Removed dummy use cases - now using real company data from database
        print(f"[VectorStore] Initialized (no dummy use cases - using real CompanyData from database)")
    
    def add_use_case(self, use_case: UseCase):
        """Add a new use case to the store."""
        self.use_cases.append(use_case)
    
    def search(
        self,
        query: str,
        industry: Optional[str] = None,
        use_case_type: Optional[str] = None,
        limit: int = 5,
    ) -> List[Dict[str, Any]]:
        """
        Semantic search for relevant use cases.
        Uses simple keyword matching for now (can be enhanced with Ollama embeddings).
        """
        query_lower = query.lower()
        scored: List[tuple[float, UseCase]] = []
        
        for uc in self.use_cases:
            # Filter by industry if specified
            if industry and uc.industry.lower() != industry.lower():
                continue
            
            # Filter by type if specified
            if use_case_type and uc.use_case_type != use_case_type:
                continue
            
            # Simple keyword-based relevance scoring
            text = uc.to_text().lower()
            score = 0.0
            
            # Title match (highest weight)
            if query_lower in uc.title.lower():
                score += 10.0
            
            # Description match
            if query_lower in text:
                score += 5.0
            
            # Word overlap
            query_words = set(query_lower.split())
            text_words = set(text.split())
            overlap = len(query_words & text_words)
            score += overlap * 2.0
            
            if score > 0:
                scored.append((score, uc))
        
        # Sort by score descending
        scored.sort(key=lambda x: x[0], reverse=True)
        
        # Return top results
        results = [uc.to_dict() for _, uc in scored[:limit]]
        print(f"[VectorStore] Search query='{query}', industry={industry}, found {len(results)} results")
        return results
    
    def get_by_industry(self, industry: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get use cases for a specific industry."""
        filtered = [
            uc.to_dict()
            for uc in self.use_cases
            if uc.industry.lower() == industry.lower()
        ]
        return filtered[:limit]


# Global singleton instance
vector_store = VectorStore()
