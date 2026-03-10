"""
LeadDiscoveryAgent — Agent 1 of 4

Responsibilities:
- Parse geography into per-country list
- Call SerperService.search_companies(industry, country, limit) for each country
- Deduplicate results by name + website
- Normalise into the shape downstream agents expect
"""

from typing import List, Dict, Any
from app.services.serper_service import serper_service
from .base_agent import AgentState, BaseAgent


class LeadDiscoveryAgent(BaseAgent):

    def run(self, state: AgentState) -> AgentState:
        """
        Discover real B2B target companies.

        KEY DESIGN: Never builds a raw query string.
        Passes `industry` and `country` separately to SerperService so it can
        construct a clean, Serper-safe query internally — no 400 errors from
        broken '( OR  OR new)' syntax.
        """
        task_data = state["results"].get("discovery_request", {})
        industry = task_data.get("industry", "").strip()
        geography = task_data.get("geography", "")
        limit = int(task_data.get("limit", 10))

        countries = [c.strip() for c in geography.split(",") if c.strip()]
        if not countries:
            countries = [geography.strip()] if geography.strip() else ["United States"]

        print(
            f"[LeadDiscoveryAgent] industry='{industry}' | "
            f"countries={countries} | limit={limit}"
        )

        companies = self._search_all_countries(industry, countries, limit)

        print(f"[LeadDiscoveryAgent] Total unique companies found: {len(companies)}")

        discovered = self._normalise(companies, limit)

        state["results"]["discovered_companies"] = discovered
        state["results"]["extracted_companies"] = discovered
        state["messages"].append({
            "role": "assistant",
            "content": f"Discovered {len(discovered)} companies across {len(countries)} countries",
        })
        print(f"[LeadDiscoveryAgent] Complete: {len(discovered)} companies ready for qualification")
        return state

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _dedupe(self, items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        seen: set = set()
        out = []
        for c in items:
            key = (
                (c.get("name", "") or "").strip().lower(),
                (c.get("website", "") or "").strip().lower(),
            )
            if not key[0] or key in seen:
                continue
            seen.add(key)
            out.append(c)
        return out

    def _search_all_countries(
        self, industry: str, countries: List[str], limit: int
    ) -> List[Dict[str, Any]]:
        per_country_limit = max(3, (limit // len(countries)) + 2)
        companies: List[Dict[str, Any]] = []

        # Pass 1: one search per country
        for country in countries:
            print(f"[LeadDiscoveryAgent] Searching: country='{country}' limit={per_country_limit}")
            results = serper_service.search_companies(
                industry=industry,
                country=country,
                limit=per_country_limit,
            )
            companies.extend(results)
            companies = self._dedupe(companies)
            print(f"[LeadDiscoveryAgent] Running total after '{country}': {len(companies)}")
            if len(companies) >= limit:
                break

        # Pass 2: fallback — retry first country with wider limit if still short
        if len(companies) < max(1, limit // 2) and countries:
            print(f"[LeadDiscoveryAgent] Fallback: retrying '{countries[0]}' with limit={limit}")
            fallback = serper_service.search_companies(
                industry=industry,
                country=countries[0],
                limit=limit,
            )
            companies.extend(fallback)
            companies = self._dedupe(companies)

        # Pass 3: lightweight extra search if still short
        if len(companies) < limit and countries:
            print(f"[LeadDiscoveryAgent] Extra search: '{countries[0]}' limit={limit * 2}")
            extra = serper_service.search_companies(
                industry=industry,
                country=countries[0],
                limit=limit * 2,
            )
            companies.extend(extra)
            companies = self._dedupe(companies)

        return companies

    def _normalise(
        self, companies: List[Dict[str, Any]], limit: int
    ) -> List[Dict[str, Any]]:
        """Convert SerperService results into the shape downstream agents expect."""
        discovered = []
        for comp in companies[:limit]:
            name = (comp.get("name") or "").strip()
            if not name:
                continue
            website = comp.get("website", "")
            discovered.append({
                "name": name,
                "snippet": comp.get("snippet", ""),
                "link": website,
                "website": self._extract_domain(website),
                "confidence": comp.get("confidence", 0.0),
            })
        return discovered