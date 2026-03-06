"""
LinkedIn enrichment service for contact discovery and profile information.
Uses SERPER to search LinkedIn profiles and extract public information.
"""
from typing import List, Dict, Any, Optional
from app.services.serper_service import serper_service
import re


class LinkedInService:
    """Service for LinkedIn profile enrichment and contact discovery."""
    
    def search_linkedin_profiles(
        self,
        company_name: str,
        role_keywords: Optional[List[str]] = None,
        limit: int = 5,
    ) -> List[Dict[str, Any]]:
        """
        Search for LinkedIn profiles of decision-makers at a company.
        Uses SERPER to search LinkedIn public profiles.
        """
        if not role_keywords:
            role_keywords = ["CTO", "CEO", "COO", "Head of Data", "VP"]
        
        role_query = " OR ".join(role_keywords)
        query = f'"{company_name}" ({role_query}) site:linkedin.com/in'
        
        print(f"[LinkedInService] Searching LinkedIn profiles: {query}")
        results = serper_service.search_web(query, limit=limit * 2)
        
        profiles = []
        seen_urls = set()
        
        for result in results:
            link = result.get("link", "")
            title = result.get("title", "")
            snippet = result.get("snippet", "")
            
            # Extract LinkedIn profile URL
            if "linkedin.com/in/" not in link.lower():
                continue
            
            # Dedupe by URL
            profile_id = link.split("linkedin.com/in/")[-1].split("/")[0].split("?")[0]
            if profile_id in seen_urls:
                continue
            seen_urls.add(profile_id)
            
            # Extract name from title (common pattern: "Name - Title - Company | LinkedIn")
            name = ""
            if " - " in title:
                name = title.split(" - ")[0].strip()
            elif "|" in title:
                name = title.split("|")[0].strip()
            
            # Extract role from title or snippet
            role = self._extract_role(title, snippet)
            
            profiles.append({
                "name": name,
                "role": role,
                "linkedin_url": link,
                "profile_snippet": snippet,
                "company": company_name,
            })
            
            if len(profiles) >= limit:
                break
        
        print(f"[LinkedInService] Found {len(profiles)} LinkedIn profiles for {company_name}")
        return profiles
    
    def _extract_role(self, title: str, snippet: str) -> str:
        """Extract role from LinkedIn title/snippet."""
        text = f"{title} {snippet}".lower()
        
        role_patterns = [
            ("chief technology officer", "CTO"),
            ("chief executive officer", "CEO"),
            ("chief operating officer", "COO"),
            ("chief data officer", "CDO"),
            ("head of data", "Head of Data"),
            ("vice president", "VP"),
            ("director", "Director"),
        ]
        
        for pattern, role in role_patterns:
            if pattern in text:
                return role
        
        return "Senior Leadership"
    
    def enrich_contact_with_linkedin(
        self,
        contact_name: str,
        company_name: str,
        role: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """
        Enrich a contact with LinkedIn profile information.
        """
        if not role:
            role_keywords = None
        else:
            role_keywords = [role]
        
        profiles = self.search_linkedin_profiles(
            company_name=company_name,
            role_keywords=role_keywords,
            limit=3,
        )
        
        # Try to match by name
        contact_name_lower = contact_name.lower()
        for profile in profiles:
            profile_name = profile.get("name", "").lower()
            if contact_name_lower in profile_name or profile_name in contact_name_lower:
                return profile
        
        # Return first match if no name match
        if profiles:
            return profiles[0]
        
        return None


# Global singleton instance
linkedin_service = LinkedInService()
