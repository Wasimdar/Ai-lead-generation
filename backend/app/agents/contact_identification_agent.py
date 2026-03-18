"""
ContactIdentificationAgent — Agent 3 of 4

Responsibilities:
- For each qualified lead, search LinkedIn + web for real decision-makers
- Use LLM to extract names/roles from web snippets
- Infer pattern-based emails from confirmed names
- Deduplicate contacts across all three sources
- Fall back to snippet-based extraction if LLM finds nothing
"""

from typing import List, Dict, Any
from app.services.serper_service import serper_service
from app.services.linkedin_service import linkedin_service
from app.services.ollama_service import ollama_service
from app.services.email_validation_service import validate_email
from .base_agent import AgentState, BaseAgent


class ContactIdentificationAgent(BaseAgent):

    def run(self, state: AgentState) -> AgentState:
        qualified_leads = state["results"].get("qualified_leads", [])
        contacts = []

        for idx, lead in enumerate(qualified_leads):
            company_name = lead["company"].get("name", "")
            website = lead["company"].get("website", "")
            domain = self._extract_domain(website)

            enriched = self._find_contacts(idx, company_name, website, domain)

            if enriched:
                lead["decision_makers"] = enriched[:5]

            contacts.append({
                "company": company_name,
                "potential_contacts": lead.get("decision_makers", []),
            })

        state["results"]["qualified_leads"] = qualified_leads
        state["results"]["identified_contacts"] = contacts
        state["messages"].append({
            "role": "assistant",
            "content": f"Identified contacts for {len(contacts)} companies",
        })
        return state

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _find_contacts(
        self, idx: int, company_name: str, website: str, domain: str
    ) -> List[Dict[str, Any]]:
        # Source 1: LinkedIn structured search
        linkedin_profiles = linkedin_service.search_linkedin_profiles(
            company_name=company_name,
            role_keywords=["CTO", "CEO", "COO", "Head of Data", "VP"],
            limit=3,
        )

        # Source 2: Broad web search → LLM extraction
        query = (
            f'"{company_name}" (CEO OR CTO OR COO OR "Head of" OR VP) '
            f'(site:linkedin.com/in OR leadership OR team)'
        )
        web_results = serper_service.search_web(query, limit=10)
        llm_extracted = self._extract_contacts_with_llm(company_name, web_results)

        # Merge all sources
        enriched: List[Dict[str, Any]] = []
        seen: set = set()

        def _add(c_name, c_role, c_url, c_reason):
            if not c_name or not self._looks_like_name(c_name):
                return
            slug = f"{c_name.lower()}-{(c_role or '').lower()}"
            if slug in seen or (c_url and c_url in seen):
                return
            email, pattern = self._infer_email(c_name, domain)
            if not email:
                return
            res = validate_email(email)
            confidence = "verified" if res.get("valid") else "pattern-based"
            enriched.append({
                "id": f"d{idx+1}-{len(enriched)+1}",
                "role": c_role or "Senior Leadership",
                "department": "Executive",
                "relevance_reason": c_reason,
                "name": c_name,
                "email": email,
                "email_pattern": pattern,
                "is_email_original": "false",
                "email_confidence": confidence,
                "linkedin_url": c_url or "",
            })
            seen.add(slug)
            if c_url:
                seen.add(c_url)

        for p in linkedin_profiles:
            _add(p.get("name"), p.get("role"), p.get("linkedin_url"),
                 f"LinkedIn profile found for {company_name} decision-maker.")

        for c in llm_extracted:
            _add(c.get("name"), c.get("role"), c.get("linkedin_url"),
                 f"Leadership contact identified from web research for {company_name}.")

        # Source 3: Pattern-based snippet extraction as last resort
        if not enriched:
            for wc in self._extract_from_snippets(company_name, website, web_results, idx):
                _add(wc.get("name"), wc.get("role"), wc.get("linkedin_url"),
                     wc.get("relevance_reason", ""))

        return enriched

    def _extract_contacts_with_llm(
        self, company_name: str, search_results: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        if not search_results:
            return []
        snippets = [
            f"TITLE: {r.get('title')}\nSNIPPET: {r.get('snippet')}\nURL: {r.get('link')}"
            for r in search_results
        ]
        prompt = f"""You are an expert at identifying company leadership from search results.
COMPANY: {company_name}

SEARCH RESULTS:
{"---".join(snippets[:10])}

Extract names and roles of decision-makers (CEO, CTO, VP, Directors) for {company_name}.
ONLY extract people where you have a clear NAME and a ROLE.

Return ONLY a JSON array of objects with keys: name, role, linkedin_url, confidence.
If no clear names found, return [].
The "name" field MUST be a real person's name (e.g. "Jane Smith"), NOT a job title.
"""
        try:
            raw = ollama_service.generate_text(prompt)
            result = self._parse_llm_json_array(raw)
            return result if isinstance(result, list) else []
        except Exception as e:
            print(f"[ContactIdentificationAgent] LLM extraction error: {e}")
            return []

    def _extract_from_snippets(
        self,
        company_name: str,
        website: str,
        results: List[Dict[str, Any]],
        idx: int,
    ) -> List[Dict[str, Any]]:
        """Pattern-based extraction from web snippet text (no LLM)."""
        domain = self._extract_domain(website)
        found: List[Dict[str, Any]] = []
        seen: set = set()

        for r in results:
            title = r.get("title", "")
            link = r.get("link", "")
            snippet = r.get("snippet", "")
            text = f"{title} {snippet}"

            candidate_name = ""
            if " - " in title:
                first_part = title.split(" - ")[0].strip()
                if self._looks_like_name(first_part):
                    candidate_name = first_part

            role = self._role_from_text(text)
            if role == "Senior Leadership" and "linkedin.com/in" not in link.lower():
                continue

            email, pattern_desc = ("", "")
            if candidate_name and domain:
                email, pattern_desc = self._infer_email(candidate_name, domain)

            key = (candidate_name.lower(), role.lower(), link.lower())
            if key in seen:
                continue
            seen.add(key)

            confidence = "inferred"
            if email:
                res = validate_email(email)
                confidence = "verified" if res.get("valid") else "pattern-based"
            found.append({
                "id": f"d{idx+1}-{len(found)+1}",
                "role": role,
                "department": "Executive",
                "relevance_reason": (
                    f"Likely decision-maker for AI initiatives at {company_name}."
                    + (f" Email inferred using pattern '{pattern_desc}'." if email else "")
                ),
                "name": candidate_name,
                "email": email,
                "email_pattern": pattern_desc if email else "",
                "is_email_original": "false" if email else "true",
                "email_confidence": confidence,
                "linkedin_url": link if "linkedin.com/in" in link.lower() else "",
            })

        return found[:5]