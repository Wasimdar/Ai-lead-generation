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

        Supports multiple industries and multiple countries: runs a search per
        (industry, country) pair and merges/dedupes so selecting more filters
        yields more variety.
        """
        task_data = state["results"].get("discovery_request", {})
        limit = int(task_data.get("limit", 10))

        # Resolve industries: list from "industries" or single "industry"
        raw_industries = task_data.get("industries")
        if raw_industries and isinstance(raw_industries, list):
            industries = [str(i).strip() for i in raw_industries if str(i).strip()]
        else:
            single = (task_data.get("industry") or "").strip()
            industries = [single] if single else []

        if not industries:
            industries = ["BFSI"]

        # Resolve countries: list from "geographies" or split "geography" by comma
        raw_geos = task_data.get("geographies")
        if raw_geos and isinstance(raw_geos, list):
            countries = [str(g).strip() for g in raw_geos if str(g).strip()]
        else:
            geography = task_data.get("geography") or ""
            countries = [c.strip() for c in geography.split(",") if c.strip()]

        if not countries:
            countries = ["United States"]

        print(
            f"[LeadDiscoveryAgent] industries={industries} | "
            f"countries={countries} | limit={limit}"
        )

        companies = self._search_industries_and_countries(industries, countries, limit)

        print(f"[LeadDiscoveryAgent] Total unique companies found: {len(companies)}")

        discovered = self._normalise(companies, limit)

        state["results"]["discovered_companies"] = discovered
        state["results"]["extracted_companies"] = discovered
        state["messages"].append({
            "role": "assistant",
            "content": f"Discovered {len(discovered)} companies across {len(industries)} industries and {len(countries)} countries",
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

    def _search_industries_and_countries(
        self, industries: List[str], countries: List[str], limit: int
    ) -> List[Dict[str, Any]]:
        """Run search for each (industry, country) pair; merge and dedupe."""
        pairs = [(ind, c) for ind in industries for c in countries]
        per_pair_limit = max(2, (limit // len(pairs)) + 2)
        companies: List[Dict[str, Any]] = []

        for industry, country in pairs:
            if len(companies) >= limit:
                break
            print(f"[LeadDiscoveryAgent] Searching: industry='{industry}' country='{country}' limit={per_pair_limit}")
            results = serper_service.search_companies(
                industry=industry,
                country=country,
                limit=per_pair_limit,
            )
            for r in results:
                r["_industry"] = industry
                r["_geography"] = country
            companies.extend(results)
            companies = self._dedupe(companies)
            print(f"[LeadDiscoveryAgent] Running total: {len(companies)}")

        # Fallback: if still short, retry first (industry, country) with higher limit
        if len(companies) < max(1, limit // 2) and pairs:
            ind, c = pairs[0]
            print(f"[LeadDiscoveryAgent] Fallback: retrying '{ind}' / '{c}' limit={limit}")
            fallback = serper_service.search_companies(industry=ind, country=c, limit=limit)
            for r in fallback:
                r["_industry"] = ind
                r["_geography"] = c
            companies.extend(fallback)
            companies = self._dedupe(companies)

        if len(companies) < limit and pairs:
            ind, c = pairs[0]
            print(f"[LeadDiscoveryAgent] Extra search: '{ind}' / '{c}' limit={limit * 2}")
            extra = serper_service.search_companies(industry=ind, country=c, limit=limit * 2)
            for r in extra:
                r["_industry"] = ind
                r["_geography"] = c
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
                "industry": comp.get("_industry", ""),
                "geography": comp.get("_geography", ""),
            })
        return discovered