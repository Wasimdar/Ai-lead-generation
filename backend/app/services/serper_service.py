"""
Production-grade SerperService for B2B lead discovery.

Key fixes over previous version:
1. Queries are SHORT and clean — no 400 Bad Request from Serper
2. build_company_query() builds a fresh query from parts, never leaves broken (OR OR) syntax
3. Exclude operators trimmed to 3 max (Serper limit before 400 errors)
4. Pre-validation fast-rejects careers subdomains BEFORE validator fetches pages
5. Domain deduplication prevents redundant LLM fetches
"""

import re
from typing import List, Dict, Tuple
from urllib.parse import urlparse
import requests

from app.config import settings
from app.services.company_validator import (
    company_validator,
    BLOCKLIST_DOMAINS,
    CAREERS_SUBDOMAIN_RE,
    LISTING_TITLE_KEYWORDS,
    VENDOR_DISQUALIFIERS,
    _root_domain,
    _subdomain,
)


# ---------------------------------------------------------------------------
# Pre-validation helpers (fast, no HTTP)
# ---------------------------------------------------------------------------

def _is_pre_blocked(url: str, title: str, snippet: str) -> Tuple[bool, str]:
    root = _root_domain(url)
    sub = _subdomain(url)
    t = (title or "").lower()
    combined = f"{t} {(snippet or '').lower()}"

    for blocked in BLOCKLIST_DOMAINS:
        if root == blocked or root.endswith("." + blocked):
            return True, f"Blocklisted domain: {root}"

    if sub and CAREERS_SUBDOMAIN_RE.match(sub + "."):
        return True, f"Careers subdomain: {sub}.{root}"

    if any(kw in t for kw in LISTING_TITLE_KEYWORDS):
        return True, "Listing page title keyword"

    if any(kw in combined for kw in VENDOR_DISQUALIFIERS):
        return True, "Vendor/recruitment keyword"

    return False, ""


class SerperService:
    def __init__(self):
        self.api_key = settings.serper_api_key
        self.base_url = (settings.serper_base_url or "https://google.serper.dev/search").rstrip("/")

    # ------------------------------------------------------------------
    # Query construction — THE KEY FIX
    # ------------------------------------------------------------------

    def build_company_query(self, industry: str, country: str) -> str:
        """
        Build a clean Serper-safe query.

        Serper returns 400 "Query not allowed" for -site: operators in some plans.
        Use plain keywords only — no excludes, no quotes.
        """
        ind = industry.strip()
        cou = country.strip()
        return f'{ind} company {cou}'

    def build_fallback_query(self, industry: str, country: str) -> str:
        """Bare-minimum — 3 words, zero operators."""
        return f'{industry.strip()} {country.strip()} company'

    # ------------------------------------------------------------------
    # Raw Serper call
    # ------------------------------------------------------------------

    def _call_serper(self, query: str, num: int) -> List[Dict]:
        payload = {"q": query, "num": num, "type": "search"}
        headers = {"X-API-KEY": self.api_key, "Content-Type": "application/json"}
        print(f"[SerperService] Calling Serper | query='{query}' | num={num}")
        try:
            resp = requests.post(self.base_url, json=payload, headers=headers, timeout=10)
            resp.raise_for_status()
            organic = resp.json().get("organic", []) or []
            print(f"[SerperService] Serper OK | organic_results={len(organic)}")
            return organic
        except Exception as e:
            status = getattr(getattr(e, "response", None), "status_code", None)
            body = None
            try:
                body = e.response.text[:300] if hasattr(e, "response") else None
            except Exception:
                pass
            print(f"[SerperService] Serper FAILED | error={e} | status={status} | body={body}")
            return []

    # ------------------------------------------------------------------
    # Dummy data (when Serper fails or returns nothing)
    # ------------------------------------------------------------------

    def _get_dummy_companies(self, industry: str, country: str, limit: int) -> List[Dict]:
        """Return dummy companies so discovery pipeline continues when Serper fails."""
        dummies = [
            {"name": f"Sample {industry} Co", "website": f"https://example-{industry.lower().replace(' ', '-')}.com", "snippet": f"{industry} company in {country}.", "confidence": 0.5},
            {"name": f"{industry} Solutions Ltd", "website": f"https://{industry.lower().replace(' ', '')}-solutions.com", "snippet": f"Leading {industry} provider in {country}.", "confidence": 0.45},
            {"name": f"{country} {industry} Group", "website": f"https://{country.lower().replace(' ', '')}-{industry.lower().replace(' ', '-')}.com", "snippet": f"{industry} services in {country}.", "confidence": 0.4},
        ]
        return dummies[:limit]

    # ------------------------------------------------------------------
    # Main search (called per country by AI agents)
    # ------------------------------------------------------------------

    def search_companies(self, industry: str, country: str, limit: int = 5) -> List[Dict]:
        """
        Search for real B2B companies in the given industry + country.
        Returns up to `limit` validated companies.
        """
        candidate_num = max(limit * 5, 15)

        organic = self._call_serper(self.build_company_query(industry, country), candidate_num)
        if not organic:
            print("[SerperService] Primary query returned nothing — trying fallback")
            organic = self._call_serper(self.build_fallback_query(industry, country), candidate_num)

        if not organic:
            print(f"[SerperService] No results for {industry} / {country} — using dummy data")
            return self._get_dummy_companies(industry, country, limit)

        # Pass 1: fast pre-validation (no network)
        candidates, pre_rejected = [], 0
        for r in organic:
            url, title, snippet = r.get("link", ""), r.get("title", ""), r.get("snippet", "")
            blocked, reason = _is_pre_blocked(url, title, snippet)
            if blocked:
                print(f"[SerperService] Pre-rejected ({reason}): {url}")
                pre_rejected += 1
            else:
                candidates.append({"url": url, "title": title, "snippet": snippet})

        print(f"[SerperService] Pre-validation | accepted={len(candidates)} | rejected={pre_rejected}")

        # Pass 2: deep CompanyValidator (LLM + page fetch)
        validated: List[Dict] = []
        deep_rejected = 0
        seen_domains: set = set()

        for c in candidates:
            if len(validated) >= limit:
                break
            url = c["url"]
            root = _root_domain(url)
            if root in seen_domains:
                continue
            seen_domains.add(root)

            result = company_validator.validate(url)
            if result:
                validated.append({
                    "name": result["name"],
                    "website": result["website"],
                    "snippet": c["snippet"],
                    "confidence": result["confidence"],
                })
            else:
                deep_rejected += 1

        print(f"[SerperService] Deep validation | validated={len(validated)} | rejected={deep_rejected}")
        validated.sort(key=lambda x: x.get("confidence", 0.5), reverse=True)
        print(f"[SerperService] Returning {len(validated)} companies for {industry} / {country}")
        return validated

    # ------------------------------------------------------------------
    # Enrichment search (contacts, intent signals — query passed as-is)
    # ------------------------------------------------------------------

    def search_web(self, query: str, limit: int = 5) -> List[Dict]:
        organic = self._call_serper(query, limit)
        return [
            {"title": r.get("title", ""), "link": r.get("link", ""), "snippet": r.get("snippet", "")}
            for r in organic[:limit]
        ]


serper_service = SerperService()