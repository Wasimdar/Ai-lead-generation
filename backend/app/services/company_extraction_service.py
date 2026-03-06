"""
Service for extracting company information from news articles and content using LLM.

This service takes news articles, blog posts, and content that mention companies,
then uses LLM to extract:
- Company names
- Their AI/automation needs
- Contact information
- Industry and location
- Specific use cases they need
"""

import json
import re
from typing import List, Dict, Any, Optional
from app.services.ollama_service import ollama_service


class CompanyExtractionService:
    """Extract companies and their AI needs from news articles and content."""

    def extract_companies_from_content(
        self,
        content_title: str,
        content_snippet: str,
        content_url: str = "",
        industry: str = ""
    ) -> List[Dict[str, Any]]:
        """
        Extract companies mentioned in content that need AI/automation solutions.
        
        Args:
            content_title: Title of the article/content
            content_snippet: Body/snippet of the article
            content_url: URL where content was found
            industry: Industry focus (e.g., "Healthcare")
        
        Returns:
            List of extracted company dicts with:
            - name: Company name
            - industry: Industry
            - location: Location/geography
            - ai_needs: Specific AI/automation needs mentioned
            - signals: Why they need AI (hiring, expansion, etc.)
            - source_url: Where this info was found
            - source_title: Title of source article
        """
        
        prompt = f"""You are an expert at analyzing news articles and extracting company information.

ARTICLE TITLE: {content_title}
ARTICLE CONTENT: {content_snippet[:2000]}
SOURCE URL: {content_url}
Your task: Extract ALL companies mentioned in this content that are potential leads (actual businesses, not tech vendors or news sites).

CRITICAL INSTRUCTION: If the article/page is ABOUT a single company (e.g., a company homepage, an announcement about their expansion, or their hiring page), EXTRACT THAT COMPANY even if it is not mentioned as a third party.

For EACH company, return a JSON object with:
{{
  "company_name": "exact company name",
  "location": "city, country or region if found",
  "industry": "industry sector if found",
  "reason_for_ai": "briefly why this company is a good lead (e.g. growing, hiring, manual business processes)",
  "specific_ai_needs": [
    "suggested ai/automation area based on their business"
  ],
  "signals": [
    "hiring|expansion|funding|innovation|modernization|growth"
  ],
  "confidence": "high|medium|low"
}}

Return ONLY a JSON array. If no companies found, return empty array [].

Focus on:
- Actual company names (e.g. "Nuffield Health", "Wecovr")
- Companies that are likely to need AI for business process automation
- REAL businesses with their own operations, NOT consulting firms, news publications, and not marketing agencies

Example output:
[
  {{
    "company_name": "Mayo Clinic",
    "location": "Rochester, Minnesota, USA",
    "industry": "Healthcare",
    "reason_for_ai": "Expanding clinical AI services and hiring AI specialists",
    "specific_ai_needs": ["Clinical decision support", "Medical imaging analysis", "Patient data automation"],
    "signals": ["Hiring 50+ AI specialists", "New AI research center", "Investment in technology"],
    "confidence": "high"
  }}
]
"""

        print(f"[CompanyExtraction] Extracting companies from: {content_title[:80]}")
        
        try:
            raw = ollama_service.generate_text(prompt)
            
            # Parse JSON response
            companies = json.loads(raw)
            
            # Ensure it's a list
            if not isinstance(companies, list):
                companies = [companies] if companies else []
            
            # Validate and enrich each company
            validated = []
            for comp in companies:
                if self._is_valid_company_extraction(comp):
                    # Add source information
                    comp["extracted_from_url"] = content_url
                    comp["extracted_from_title"] = content_title
                    comp["extraction_type"] = "news_mining"
                    validated.append(comp)
                    print(f"[CompanyExtraction] Extracted: {comp.get('company_name', 'Unknown')} - {comp.get('specific_ai_needs', [])}")
            
            return validated
            
        except json.JSONDecodeError as e:
            print(f"[CompanyExtraction] JSON parse error: {e}")
            print(f"[CompanyExtraction] Raw response: {raw[:500]}")
            return []
        except Exception as e:
            print(f"[CompanyExtraction] Error extracting companies: {e}")
            return []

    def _is_valid_company_extraction(self, company_data: Dict[str, Any]) -> bool:
        """Validate that extraction looks like a real company.

        NOTE:
        - This was previously very strict (requiring location, industry, and AI needs).
        - In practice, the snippets we get from Serper are short and often only give us
          a company NAME plus a bit of context. Requiring full structured data caused
          us to discard almost everything and return 0 companies.
        - We now accept partial extractions as long as the name looks like a real company.
        """

        name = str(company_data.get("company_name", "")).strip()

        # Require at least a plausible name
        if not name:
            return False

        # Reject if name looks like a publication or generic content, not a company
        lowered = name.lower()
        if any(
            word in lowered
            for word in [
                "news",
                "article",
                "report",
                "survey",
                "index",
                "study",
                "moonshot",
                "headline",
                "press release",
                "blog",
            ]
        ):
            return False

        # Reject clearly too short/too long names
        if len(name) < 3 or len(name) > 120:
            return False

        # If we got here, treat this as a valid company even if location/industry/ai_needs
        # are missing. Downstream agents can enrich and qualify later.
        return True

    def extract_batch_from_search_results(
        self,
        search_results: List[Dict[str, Any]],
        industry: str = ""
    ) -> List[Dict[str, Any]]:
        """
        Extract companies from multiple search results (news articles, blog posts, etc.).
        
        Args:
            search_results: List of search results from Serper (each with name/title, snippet, website/link)
            industry: Industry focus
            
        Returns:
            List of extracted companies with all details
        """
        
        print(f"[CompanyExtraction] Starting batch extraction from {len(search_results)} results")
        all_extracted = []
        
        for idx, result in enumerate(search_results):
            # Handle both Serper format (name, website, snippet) and general format (title, link, snippet)
            title = result.get("title") or result.get("name") or ""
            snippet = result.get("snippet", "")
            link = result.get("link") or result.get("website") or ""
            
            print(f"[CompanyExtraction] Result {idx}: title='{title[:60]}', snippet_len={len(snippet)}, link='{link[:60]}'")
            
            # Skip if extremely short to extract from
            if len(snippet) < 60:
                print(f"[CompanyExtraction] Skipped - snippet too short ({len(snippet)} chars)")
                continue
            
            # Extract companies from this result
            companies = self.extract_companies_from_content(
                content_title=title,
                content_snippet=snippet,
                content_url=link,
                industry=industry
            )
            
            print(f"[CompanyExtraction] Extracted {len(companies)} companies from result {idx}")
            all_extracted.extend(companies)
        
        # Dedupe by company name
        seen = set()
        unique = []
        for comp in all_extracted:
            key = (comp.get("company_name", "").lower(), comp.get("location", "").lower())
            if key not in seen:
                seen.add(key)
                unique.append(comp)
        
        print(f"[CompanyExtraction] Extracted {len(unique)} unique companies from {len(search_results)} sources")
        return unique


# Global singleton
company_extraction_service = CompanyExtractionService()
