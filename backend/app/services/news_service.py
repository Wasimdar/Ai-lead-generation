"""
News API service for industry research and signal detection.
Uses SERPER news search endpoint to find relevant industry news and announcements.
"""
from typing import List, Dict, Any, Optional
from app.services.serper_service import serper_service
import requests
from app.config import settings
from datetime import datetime, timedelta


class NewsService:
    """Service for fetching industry news and company announcements."""

    def __init__(self):
        self.api_key = settings.serper_api_key
        self.news_url = (settings.serper_news_url or "https://google.serper.dev/news").rstrip("/")
    
    def search_industry_news(
        self,
        industry: str,
        keywords: Optional[List[str]] = None,
        days_back: int = 30,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        """
        Search for industry news and announcements.
        """
        query_parts = [industry]
        if keywords:
            query_parts.extend(keywords)
        query = " ".join(query_parts)
        
        payload = {
            "q": query,
            "num": limit,
        }
        headers = {
            "X-API-KEY": self.api_key,
            "Content-Type": "application/json",
        }
        
        try:
            print(f"[NewsService] Searching news: {query}")
            response = requests.post(self.news_url, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()
            
            news_items = data.get("news", []) or []
            
            # Format results
            formatted = []
            for item in news_items[:limit]:
                formatted.append({
                    "title": item.get("title", ""),
                    "snippet": item.get("snippet", ""),
                    "link": item.get("link", ""),
                    "source": item.get("source", ""),
                    "date": item.get("date", ""),
                    "type": "news",
                })
            
            print(f"[NewsService] Found {len(formatted)} news items")
            return formatted
        except Exception as e:
            print(f"[NewsService] News search failed: {e}")
            return []
    
    def search_company_news(
        self,
        company_name: str,
        limit: int = 5,
    ) -> List[Dict[str, Any]]:
        """
        Search for news and announcements about a specific company.
        """
        query = f'"{company_name}" (announcement OR news OR hiring OR expansion OR funding)'
        return self.search_industry_news(
            industry=company_name,
            keywords=["announcement", "news", "hiring"],
            limit=limit,
        )
    
    def get_industry_research_summary(
        self,
        industry: str,
        topics: Optional[List[str]] = None,
    ) -> str:
        """
        Get a summarized industry research report using news and LLM.
        """
        if not topics:
            topics = ["AI adoption", "digital transformation", "technology trends"]
        
        # Fetch recent news
        news = self.search_industry_news(
            industry=industry,
            keywords=topics,
            limit=15,
        )
        
        if not news:
            return f"Limited recent news available for {industry} industry. General trends suggest growing AI adoption across sectors."
        
        # Summarize news using LLM
        news_summary = "\n".join([
            f"- {item['title']} ({item['source']}, {item.get('date', 'recent')})"
            for item in news[:10]
        ])
        
        from app.services.ollama_service import ollama_service
        
        prompt = f"""
You are an industry research analyst. Summarize the following {industry} industry news into a concise research summary.

Recent News:
{news_summary}

Provide a 3-4 paragraph summary covering:
1. Key trends and developments
2. AI adoption signals
3. Market opportunities
4. Notable company activities

Keep it professional and actionable for sales teams.
"""
        
        summary = ollama_service.generate_text(prompt, max_tokens=500)
        return summary

    def get_company_research_summary(
        self,
        company_name: str,
        industry: str,
        website: Optional[str] = None,
        description: Optional[str] = None,
    ) -> str:
        """
        Get a summarized research report specific to a company and its strategic fit.
        """
        topics = [
            f"{company_name} AI adoption",
            f"{company_name} digital transformation",
            f"{company_name} business model",
            f"{industry} technology trends",
        ]
        
        # Fetch recent news about the company and its industry
        news = self.search_industry_news(
            industry=f"{company_name} {industry}",
            keywords=["AI", "innovation", "strategy"],
            limit=10,
        )
        
        news_summary = ""
        if news:
            news_summary = "Recent News & Context:\n" + "\n".join([
                f"- {item['title']} ({item['source']})"
                for item in news[:5]
            ])
        
        from app.services.ollama_service import ollama_service
        
        prompt = f"""
You are a strategic business analyst. Generate a concise, high-impact research summary for {company_name} in the {industry} industry.

Company Details:
- Name: {company_name}
- Website: {website or "Not provided"}
- Description: {description or "Not provided"}

{news_summary}

Provide a 4-paragraph summary covering:
1. **Business Overview & Key Trends**: What they do and the major trends affecting their specific niche.
2. **AI & Digital Adoption**: Their current digital footprint and signals of AI readiness.
3. **Strategic AI Opportunities**: 2-3 specific areas where AI/automation can drive the most value for THEIR business model.
4. **Strategic Fit (Our Role)**: How our AI Lead Mining and Automation services directly solve their pain points or accelerate their growth. Use "we" and "our services" to describe our value proposition.

Keep it professional, highly personalized, and actionable for a sales pitch.
"""
        
        summary = ollama_service.generate_text(prompt, max_tokens=700)
        return summary


# Global singleton instance
news_service = NewsService()
