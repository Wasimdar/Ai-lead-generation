"""
LeadQualificationAgent — Agent 2 of 4

Responsibilities:
- Score each discovered company with an LLM prompt
- Produce priority, MQL score, signals, decision makers, use cases,
  AI-generated industry insight, and top-3 pain points
- Sanitise any fabricated placeholder contacts
- Apply safe defaults when LLM output is unparseable
"""

from typing import List, Dict, Any
from app.services.ollama_service import ollama_service
from app.services.email_validation_service import validate_email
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
        prompt = f"""You are a senior **research analyst + sales assistant** specialising in AI and automation-led transformation.

Your job is NOT to dump raw data. Your job is to think like:
- A market researcher (what is really going on at this company?)
- A sales strategist (is this worth an AE's time right now, and why?)

Company name: {name}
Public context snippet (from web search): {snippet}
Focus of our services: {", ".join(service_types) if service_types else "Business process automation"}
Preferred intent signal: {intent_signal}
Public-sources-only mode: {"enabled" if strict_sources_only else "disabled"}

TASK:
1. Decide how strong this company looks as a realistic AI / automation prospect **based ONLY on the public context**.
2. Pull out 2–4 concrete buying signals (hiring, expansion, technology investments, operational pain, etc.).
3. Infer 1–3 likely senior stakeholder profiles (roles/departments) that would care about these AI/automation initiatives.
4. Propose 2–3 specific AI / automation use-cases that our firm could plausibly help with, grounded in their business model.
5. Write a 2–3 sentence **industry insight** that is specific to THIS company's market context, current business situation, and competitive position. Never use generic statements that could apply to any company.
6. Identify the **top 3 pain points** this specific company is most likely experiencing right now (operational, technical, or competitive), grounded in the public context snippet above.

Return ONLY a JSON object:
{{
  "priority": "High" | "Medium" | "Exploratory",
  "mql_score": number,
  "mql_tag": "Cold Lead" | "Warm Lead" | "High-Intent Prospect",
  "outreach_angle": "1–2 sentence, highly specific angle that an AE can use in a first email, tied to this company's situation.",
  "industry_insight": "2–3 sentences of AI-generated insight specific to this company's market context, business momentum, and why AI matters for them right now.",
  "pain_points": [
    "Specific, company-grounded pain point 1",
    "Specific, company-grounded pain point 2",
    "Specific, company-grounded pain point 3"
  ],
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
- Think like a human analyst + salesperson: be concise but sharp, not generic.
- Do NOT invent person names. Leave name empty if unknown; provide role only.
- Outreach angle must be specific to this company's business and the signals you saw, never generic.
- industry_insight must reflect THIS company's actual market context, never a boilerplate statement.
- pain_points must be grounded in the public context snippet, not generic industry platitudes.
- Use only information that could reasonably come from public web research; do not hallucinate internal data.
- Only return valid JSON, no surrounding text, markdown, or comments.
"""
        raw = ollama_service.generate_text(prompt)

        # Defaults
        priority, mql_score, mql_tag = "Medium", 70.0, "Warm Lead"
        outreach_angle = "AI-discovered opportunity. Refine with your own research."
        industry_insight = ""
        pain_points: List[str] = []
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
                industry_insight = (data.get("industry_insight") or "").strip()
                raw_pain_points = data.get("pain_points", []) or []
                pain_points = [p for p in raw_pain_points if isinstance(p, str) and p.strip()][:3]
                signals = data.get("signals", []) or []
                decision_makers = data.get("decision_makers", []) or []
                use_cases = data.get("suggested_use_cases", []) or []
        except Exception as e:
            print(f"[LeadQualificationAgent] Failed to parse JSON for '{name}': {e}")

        decision_makers = self._sanitize_decision_makers(decision_makers, idx)
        for dm in decision_makers:
            em = (dm.get("email") or "").strip()
            if em:
                res = validate_email(em)
                if res.get("valid"):
                    dm["email_confidence"] = "verified"
                # else keep existing verified|inferred|pattern-based from LLM/sanitize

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
            "industry_insight": industry_insight,
            "pain_points": pain_points,
            "signals": signals,
            "decision_makers": decision_makers,
            "suggested_use_cases": use_cases,
        }
