"""
BaseAgent — shared helpers used by all agent classes.

All agents inherit from this. No business logic lives here,
only utility methods: email inference, name validation,
domain extraction, contact sanitisation, etc.
"""

import re
import json
from typing import TypedDict, List, Dict, Any
from urllib.parse import urlparse


# ---------------------------------------------------------------------------
# Shared state schema (used by every agent and the workflow runner)
# ---------------------------------------------------------------------------

class AgentState(TypedDict):
    messages: List[Dict[str, Any]]
    current_task: str
    results: Dict[str, Any]


# ---------------------------------------------------------------------------
# Base class
# ---------------------------------------------------------------------------

class BaseAgent:

    # ------------------------------------------------------------------
    # Domain / email helpers
    # ------------------------------------------------------------------

    def _extract_domain(self, website: str) -> str:
        if not website:
            return ""
        try:
            netloc = urlparse(website).netloc or website
            return netloc.replace("www.", "").strip().lower()
        except Exception:
            return ""

    def _infer_email(self, name: str, domain: str) -> tuple[str, str]:
        """Return (email, pattern_description) using first.last@domain pattern."""
        if not name or not domain:
            return "", ""
        parts = [p for p in re.split(r"\s+", name.strip()) if p]
        if len(parts) < 2:
            return "", ""
        first = re.sub(r"[^a-zA-Z]", "", parts[0]).lower()
        last = re.sub(r"[^a-zA-Z]", "", parts[-1]).lower()
        if not first or not last:
            return "", ""
        return f"{first}.{last}@{domain}", "first.last@company-domain"

    def _generate_alternative_email_patterns(self, name: str, domain: str) -> List[tuple[str, str]]:
        if not name or not domain:
            return []
        parts = [p for p in re.split(r"\s+", name.strip()) if p]
        if len(parts) < 2:
            return []
        first = re.sub(r"[^a-zA-Z]", "", parts[0]).lower()
        last = re.sub(r"[^a-zA-Z]", "", parts[-1]).lower()
        if not first or not last:
            return []
        return [
            (f"{first}.{last}@{domain}", "first.last@company-domain"),
            (f"{first}{last}@{domain}", "firstlast@company-domain"),
            (f"{first[0]}.{last}@{domain}", "f.last@company-domain"),
            (f"{first}_{last}@{domain}", "first_last@company-domain"),
            (f"{last}.{first}@{domain}", "last.first@company-domain"),
        ]

    # ------------------------------------------------------------------
    # Name / role helpers
    # ------------------------------------------------------------------

    def _looks_like_name(self, raw: str) -> bool:
        s = raw.strip()
        if len(s) < 4 or len(s) > 40:
            return False
        if "|" in s or ":" in s or "/" in s:
            return False
        if not re.match(r"^[A-Za-z][A-Za-z\.\-'\s]+$", s):
            return False
        job_titles = {
            "hr", "manager", "ceo", "cto", "coo", "vp", "director", "head of",
            "recruitment", "leadership", "team", "executive", "officer",
            "specialist", "engineer",
        }
        lowered = s.lower()
        if any(
            lowered == t or lowered.startswith(f"{t} ") or f" {t}" in lowered
            for t in job_titles
        ):
            return False
        tokens = [t for t in s.split() if t]
        return 2 <= len(tokens) <= 4

    def _role_from_text(self, text: str) -> str:
        t = text.lower()
        role_map = [
            ("chief executive officer", "Chief Executive Officer"),
            ("ceo", "Chief Executive Officer"),
            ("chief technology officer", "Chief Technology Officer"),
            ("cto", "Chief Technology Officer"),
            ("chief operating officer", "Chief Operating Officer"),
            ("coo", "Chief Operating Officer"),
            ("chief data officer", "Chief Data Officer"),
            ("cdo", "Chief Data Officer"),
            ("chief marketing officer", "Chief Marketing Officer"),
            ("cmo", "Chief Marketing Officer"),
            ("vp", "Vice President"),
            ("director", "Director"),
            ("head of", "Head of Department"),
        ]
        for key, val in role_map:
            if key in t:
                return val
        return "Senior Leadership"

    # ------------------------------------------------------------------
    # Contact sanitisation
    # ------------------------------------------------------------------

    def _is_placeholder_contact(self, name: str, email: str) -> bool:
        name_l = (name or "").strip().lower()
        email_l = (email or "").strip().lower()
        placeholder_names = {
            "john doe", "jane doe", "primary decision maker",
            "contact person", "sample name",
        }
        if name_l in placeholder_names:
            return True
        if "john.doe@" in email_l or "jane.doe@" in email_l:
            return True
        if re.search(r"\b(doe|test|sample)\b", name_l):
            return True
        return False

    def _sanitize_decision_makers(
        self, decision_makers: List[Dict[str, Any]], idx: int
    ) -> List[Dict[str, Any]]:
        cleaned = [
            d for d in decision_makers
            if not self._is_placeholder_contact(d.get("name", ""), d.get("email", ""))
        ]
        if not cleaned:
            cleaned = [
                {
                    "id": f"d{idx+1}-1", "role": "Chief Technology Officer",
                    "department": "Technology",
                    "relevance_reason": "Owns technology strategy and AI adoption roadmap.",
                    "name": "", "email": "", "email_confidence": "inferred", "linkedin_url": "",
                },
                {
                    "id": f"d{idx+1}-2", "role": "Chief Operating Officer",
                    "department": "Operations",
                    "relevance_reason": "Drives process efficiency and transformation initiatives.",
                    "name": "", "email": "", "email_confidence": "inferred", "linkedin_url": "",
                },
            ]
        return cleaned

    # ------------------------------------------------------------------
    # Robust JSON extraction (handles LLM markdown fences + preamble)
    # ------------------------------------------------------------------

    def _parse_llm_json_object(self, raw: str) -> dict:
        """Extract first {...} block from LLM output. Returns {} on failure."""
        clean = re.sub(r"```(?:json)?", "", raw).strip().rstrip("```").strip()
        match = re.search(r"\{.*\}", clean, re.DOTALL)
        if not match:
            return {}
        return json.loads(match.group())

    def _parse_llm_json_array(self, raw: str) -> list:
        """Extract first [...] block from LLM output. Returns [] on failure."""
        clean = re.sub(r"```(?:json)?", "", raw).strip().rstrip("```").strip()
        match = re.search(r"\[.*\]", clean, re.DOTALL)
        if not match:
            return []
        return json.loads(match.group())