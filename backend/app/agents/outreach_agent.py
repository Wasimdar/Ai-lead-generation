"""
OutreachAgent — Agent 4 of 4

Responsibilities:
- Generate a personalised outreach email for each identified contact
- Parse subject line and body from LLM response
"""

from typing import List, Dict, Any
from app.services.ollama_service import ollama_service
from .base_agent import AgentState, BaseAgent


class OutreachAgent(BaseAgent):

    def run(self, state: AgentState) -> AgentState:
        contacts = state["results"].get("identified_contacts", [])
        outreach_emails: List[Dict[str, Any]] = []

        for contact in contacts:
            company = contact["company"]
            contact_info = contact["potential_contacts"]

            subject, body = self._generate_email(company, contact_info)

            outreach_emails.append({
                "company": company,
                "subject": subject,
                "body": body,
                "mql_score": 75.0,
            })

        state["results"]["outreach_emails"] = outreach_emails
        state["messages"].append({
            "role": "assistant",
            "content": f"Generated {len(outreach_emails)} outreach emails",
        })
        return state

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _generate_email(
        self, company: str, contact_info: List[Dict[str, Any]]
    ) -> tuple[str, str]:
        prompt = f"""Generate a personalised B2B outreach email for {company}.
Contact info: {contact_info}
Make it professional, concise, and specific to AI/automation opportunities.
Return subject line on the first line, then a blank line, then the email body."""

        response = ollama_service.generate_text(prompt)
        lines = response.strip().split("\n")
        subject = lines[0].strip() if lines else "AI Opportunity"
        body = "\n".join(lines[2:]).strip() if len(lines) > 2 else response
        return subject, body