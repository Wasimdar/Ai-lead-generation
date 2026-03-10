"""
LeadQualificationAgent — Agent 2 of 4

Responsibilities:
- Score each discovered company with an LLM prompt
- Produce priority, MQL score, signals, decision makers, use cases
- Sanitise any fabricated placeholder contacts
- Apply safe defaults when LLM output is unparseable
"""

from typing import List, Dict, Any
from app.services.ollama_service import ollama_service
from .base_agent import AgentState, BaseAgent


class LeadQualificationAgent(BaseAgent):

    def run(self, state: AgentState) -> AgentState:
        companies = state["results"].get("discovered_companies", [])
        task_data = state["results"].get("discovery_request", {})
        service_types = task_data.get("service_types", []) or []
        intent_signal = task_data.get("intent_signal", "Any")
        strict_sources_only = bool(task_data.get("strict_sources_only", True))

        qualified_leads: List[Dict[str, Any]] = []

        for idx, company in enumerate(companies):
            name = company.get("name", "")
            snippet = company.get("snippet", "")

            lead = self._qualify_company(
                idx=idx,
                name=name,
                snippet=snippet,
                service_types=service_types,
                intent_signal=intent_signal,
                strict_sources_only=strict_sources_only,
            )
            lead["company"] = company
            qualified_leads.append(lead)

        state["results"]["qualified_leads"] = qualified_leads
        state["messages"].append({
            "role": "assistant",
            "content": f"Qualified {len(qualified_leads)} leads with structured intelligence",
        })
        return state

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _qualify_company(
        self,
        idx: int,
        name: str,
        snippet: str,
        service_types: List[str],
        intent_signal: str,
        strict_sources_only: bool,
    ) -> Dict[str, Any]:
        prompt = f"""You are an AI sales research analyst specialising in automation opportunities.

Company name: {name}
Context: {snippet}
Industry automation focus: {", ".join(service_types) if service_types else "Business process automation"}
Intent signal preference: {intent_signal}
Public-sources-only mode: {"enabled" if strict_sources_only else "disabled"}

Assess this company as a B2B automation prospect. Return ONLY a JSON object:
{{
  "priority": "High" | "Medium" | "Exploratory",
  "mql_score": number,
  "mql_tag": "Cold Lead" | "Warm Lead" | "High-Intent Prospect",
  "outreach_angle": string,
  "signals": [
    {{"id": "s1", "type": "hiring|announcement|expansion|funding|news", "title": string, "description": string, "source": string, "date": string, "strength": "strong|moderate|weak"}}
  ],
  "decision_makers": [
    {{"id": "d1", "role": string, "department": string, "relevance_reason": string, "name": string, "email": string, "email_confidence": "verified|inferred|pattern-based", "linkedin_url": string}}
  ],
  "suggested_use_cases": [
    {{"id": "u1", "title": string, "description": string, "relevance": number}}
  ]
}}

Rules:
- Do NOT invent names. Leave name empty if unknown; provide role only.
- Outreach angle must be specific to this company's business, not generic.
- Only return valid JSON, no explanation.
"""
        raw = ollama_service.generate_text(prompt)

        # Defaults
        priority, mql_score, mql_tag = "Medium", 70.0, "Warm Lead"
        outreach_angle = "AI-discovered opportunity. Refine with your own research."
        signals: List[Dict] = []
        decision_makers: List[Dict] = []
        use_cases: List[Dict] = []

        try:
            data = self._parse_llm_json_object(raw)
            if data:
                priority = data.get("priority", priority)
                mql_score = float(data.get("mql_score", mql_score))
                mql_tag = data.get("mql_tag", mql_tag)
                outreach_angle = data.get("outreach_angle", outreach_angle)
                signals = data.get("signals", []) or []
                decision_makers = data.get("decision_makers", []) or []
                use_cases = data.get("suggested_use_cases", []) or []
        except Exception as e:
            print(f"[LeadQualificationAgent] Failed to parse JSON for '{name}': {e}")

        decision_makers = self._sanitize_decision_makers(decision_makers, idx)

        if not use_cases:
            use_cases = [{
                "id": f"u{idx+1}", "title": "AI Process Optimisation",
                "description": "Reduce manual workload and improve decision speed with AI automation.",
                "relevance": 75,
            }]

        if not signals:
            signals = [{
                "id": f"s{idx+1}", "type": "news",
                "title": "Potential AI modernisation opportunity",
                "description": (snippet or "Public information indicates room for digital/AI optimisation.")[:300],
                "source": "Web Research", "date": "2026-03-05", "strength": "moderate",
            }]

        return {
            "priority": priority,
            "mql_score": mql_score,
            "mql_tag": mql_tag,
            "outreach_angle": outreach_angle,
            "signals": signals,
            "decision_makers": decision_makers,
            "suggested_use_cases": use_cases,
        }