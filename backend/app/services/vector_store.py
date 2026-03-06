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
    """In-memory vector store for use cases and case studies with semantic search."""
    
    def __init__(self):
        self.use_cases: List[UseCase] = []
        self._initialize_default_use_cases()
    
    def _initialize_default_use_cases(self):
        """Initialize with industry-specific use cases and case studies."""
        default_cases = [
            # BFSI
            UseCase(
                id="uc-bfsi-1",
                title="AI-Powered Fraud Detection",
                description="Real-time transaction monitoring using ML models to detect fraudulent patterns and reduce false positives by 40%.",
                industry="BFSI",
                use_case_type="use_case",
                metrics="40% reduction in fraud losses, 60% faster detection",
                implementation_details="ML models analyze transaction patterns, user behavior, and geolocation data in real-time",
            ),
            UseCase(
                id="cs-bfsi-1",
                title="Meridian Financial Group - Fraud Detection Implementation",
                description="Implemented AI fraud detection system processing 2M+ transactions daily, reducing fraud losses by $12M annually.",
                industry="BFSI",
                use_case_type="case_study",
                metrics="$12M annual savings, 99.2% accuracy rate",
                implementation_details="Deployed ensemble models with real-time scoring, integrated with existing core banking systems",
            ),
            UseCase(
                id="uc-bfsi-2",
                title="Intelligent Customer Service",
                description="NLP-based chatbot handling 60% of customer queries automatically with human-like responses.",
                industry="BFSI",
                use_case_type="use_case",
                metrics="60% query automation, 4.8/5 customer satisfaction",
            ),
            UseCase(
                id="uc-bfsi-3",
                title="Predictive Credit Scoring",
                description="Alternative data-driven credit assessment using ML for better risk management and inclusion.",
                industry="BFSI",
                use_case_type="use_case",
                metrics="25% improvement in approval accuracy, 15% reduction in defaults",
            ),
            
            # Healthcare
            UseCase(
                id="uc-healthcare-1",
                title="AI Diagnostic Assistance",
                description="ML-powered diagnostic support reducing misdiagnosis rates by 30% and improving treatment outcomes.",
                industry="Healthcare",
                use_case_type="use_case",
                metrics="30% reduction in misdiagnosis, 20% faster diagnosis time",
                implementation_details="Computer vision for medical imaging analysis, NLP for symptom pattern matching",
            ),
            UseCase(
                id="cs-healthcare-1",
                title="NovaCare Health Systems - Diagnostic AI",
                description="Deployed AI diagnostic assistant across 300+ hospitals, reducing diagnostic errors by 28% and improving patient outcomes.",
                industry="Healthcare",
                use_case_type="case_study",
                metrics="28% error reduction, 15% faster diagnosis, deployed across 300+ facilities",
            ),
            UseCase(
                id="uc-healthcare-2",
                title="Patient Flow Optimization",
                description="Predictive analytics for hospital resource allocation and wait time reduction.",
                industry="Healthcare",
                use_case_type="use_case",
                metrics="35% reduction in wait times, 20% better bed utilization",
            ),
            
            # Retail
            UseCase(
                id="uc-retail-1",
                title="AI Product Recommendations",
                description="Personalized recommendation engine boosting merchant conversion rates by 25% through behavioral analysis.",
                industry="Retail",
                use_case_type="use_case",
                metrics="25% conversion increase, 40% higher average order value",
            ),
            UseCase(
                id="cs-retail-1",
                title="ShopStream Commerce - Recommendation Engine",
                description="Implemented AI recommendation system for 10,000+ merchants, increasing average conversion by 28% and revenue by $45M annually.",
                industry="Retail",
                use_case_type="case_study",
                metrics="28% conversion increase, $45M annual revenue boost",
            ),
            UseCase(
                id="uc-retail-2",
                title="Demand Forecasting",
                description="ML-based inventory prediction reducing stockouts and overstock by 35%.",
                industry="Retail",
                use_case_type="use_case",
                metrics="35% reduction in stockouts, 20% inventory cost reduction",
            ),
            
            # Manufacturing
            UseCase(
                id="uc-manufacturing-1",
                title="Computer Vision Quality Inspection",
                description="Automated defect detection reducing manual inspection costs by 60% and improving quality consistency.",
                industry="Manufacturing",
                use_case_type="use_case",
                metrics="60% cost reduction, 95% defect detection accuracy",
            ),
            UseCase(
                id="cs-manufacturing-1",
                title="Precision Manufacturing Co. - Quality AI",
                description="Deployed computer vision quality inspection across 12 facilities, reducing inspection costs by $8M annually and improving defect detection to 97%.",
                industry="Manufacturing",
                use_case_type="case_study",
                metrics="$8M annual savings, 97% detection accuracy, 12 facilities",
            ),
            UseCase(
                id="uc-manufacturing-2",
                title="Predictive Maintenance",
                description="IoT + ML for equipment failure prediction, reducing downtime by 45%.",
                industry="Manufacturing",
                use_case_type="use_case",
                metrics="45% downtime reduction, 30% maintenance cost savings",
            ),
            
            # SaaS
            UseCase(
                id="uc-saas-1",
                title="AI Workflow Automation",
                description="Smart task routing and priority suggestions using NLP to improve team productivity.",
                industry="SaaS",
                use_case_type="use_case",
                metrics="30% productivity increase, 50% reduction in manual task assignment",
            ),
            UseCase(
                id="uc-saas-2",
                title="Intelligent Customer Onboarding",
                description="AI-powered onboarding flows reducing time-to-value by 40% for new customers.",
                industry="SaaS",
                use_case_type="use_case",
                metrics="40% faster onboarding, 25% higher activation rate",
            ),
        ]
        self.use_cases.extend(default_cases)
        print(f"[VectorStore] Initialized with {len(self.use_cases)} use cases and case studies")
    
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
