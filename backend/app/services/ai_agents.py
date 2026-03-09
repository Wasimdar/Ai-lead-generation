from langgraph.graph import StateGraph, END
from typing import TypedDict, List, Dict, Any
import json
import re
from urllib.parse import urlparse
from app.services.ollama_service import ollama_service
from app.services.serper_service import serper_service
from app.services.linkedin_service import linkedin_service
from app.services.news_service import news_service
from app.services.company_extraction_service import company_extraction_service


class AgentState(TypedDict):
    messages: List[Dict[str, Any]]
    current_task: str
    results: Dict[str, Any]


class AIAgents:
    def __init__(self):
        self.graph = self._build_graph()

    # Filtering patterns for real target customer companies (not AI vendors or publications)
    NON_COMPANY_KEYWORDS = [
        r'\[pdf\]', r'market size \d{4}', r'sector study', r'white ?paper',
        r'annual report', r'industry report', r'research paper', r'case study',
        r'formative evaluation', r'mixed methods',
        r'leans into', r'driving.*transformation', r'harnessing ai in',
        r'tech giants in', r'market \d{4}', r'news article', r'blog post',
        r'press release', r'\d{4} report', r'state of ai', r'survey results',
        r'moonshot', r'ai adoption index', r'ai consulting', r'consulting firm',
        r'service provider', r'software vendor', r'saas provider',
        # Article/publication patterns
        r'\d+\s+(?:biggest|best|top|leading|largest|richest)',  # "10 Biggest", "Top 5"
        r'(?:embracing|revolutionizing|harnessing|exploring|navigating)\s+',  # Article language
        r'(?:in|the)\s+(?:future|world|landscape|sector|industry)\s+(?:of|with|for)',  # "in the future of"
        r'(?:the\s+)?\w+\s+(?:in|of)\s+(?:healthcare|manufacturing|retail|finance)',  # "AI in healthcare"
        # News-style patterns
        r'\bsector\b', r'\bindustry\s+(?:sees|reports|sees)',  # "Industry sees", "Sector reports"
        r'\bhub\b', r'\bcase\s+stud', r'\bexpansion\s+hub', r'\bgrowth\s+hub',
        r'\bin-depth\b', r'\binvestigation\b', r'\btrend\b', r'\blandscape\b',
        r'sees.*rebound', r'notable.*but', r'concentrated\s+rebound',
    ]

    NON_COMPANY_SNIPPET_PATTERNS = [
        r'^in \d{4},\s',
        r'^the \w+ products and',
        r'^in the \w+, artificial',
        r"^\w+'?s \w+ system is undergoing",
        r'^some of the large companies',
        r'^more \w+ leaders are investing',
        r'market reached usd',
        r'projected to hit usd',
        r'growing at a ca?g?r',
        r'moonshots for',
        r'adoption index',
        r'harnessing.*ai.*organizations',
        r'industry sees',
        r'sector sees',
    ]

    AI_VENDOR_KEYWORDS = [
        r'consulting', r'consultancy', r'consulting firm',
        r'ai services', r'ai agency', r'software vendor',
        r'saas provider', r'platform provider', r'solution provider',
        r'implementation partner', r'system integrator', r'systems integrator',
        r'managed services', r'msp', r'staffing', r'recruiting',
    ]

    def _is_target_customer_company(self, comp_data: dict) -> bool:
        """
        Returns True only if comp_data looks like a real TARGET CUSTOMER company
        (not an article, PDF, market report, news story, or AI service vendor).
        
        Rejects obvious publications, articles, listicles, and news content.
        """
        name = (comp_data.get("name") or "").lower().strip()
        snippet = (comp_data.get("snippet") or comp_data.get("description") or "").lower().strip()
        website = (comp_data.get("website") or "").lower().strip()

        # AGGRESSIVE ARTICLE DETECTION - reject article/listicle/news title patterns
        # Examples: "10 Biggest Healthcare Companies", "Canada's health-tech industry sees rebound"
        article_patterns = [
            r'^\d+\s+',  # Starts with number: "10 Biggest", "5 Ways"
            r'^\w+\s+(?:in|of|for)\s+',  # "AI in healthcare", "Future of manufacturing"
            r'(?:how|why|what|when|where)\s+',  # Question-based articles
            r'(?:embrace|revolutionize|transform|harness|navigate|power|drive|unlock)\s+',  # Action verbs
            r':\s*',  # Has colon (typical article titles)
            r'—',  # Em dash (typical article titles)
            r"'s\s+\w+\s+(?:sees|sees|experiences|reports|faces|eyes|tackles)",  # "Company's sector sees"
            r'(?:sector|industry)\s+(?:sees|reports|faces|experiences)',  # "Industry sees"
            r'(?:sees|reports)\s+(?:notable|significant|marked)',  # "sees notable/significant"
        ]
        
        for pattern in article_patterns:
            if re.search(pattern, name, re.IGNORECASE):
                print(f"[Filter] Rejected by article pattern '{pattern}': {name}")
                return False

        # Reject names matching document/article patterns
        for pattern in self.NON_COMPANY_KEYWORDS:
            if re.search(pattern, name, re.IGNORECASE):
                print(f"[Filter] Rejected by keyword pattern '{pattern}': {name}")
                return False

        # Reject if it's an AI service provider/vendor
        for pattern in self.AI_VENDOR_KEYWORDS:
            if re.search(pattern, name, re.IGNORECASE):
                print(f"[Filter] Rejected by vendor pattern '{pattern}': {name}")
                return False
            if re.search(pattern, snippet[:200], re.IGNORECASE):  # Check first 200 chars
                return False

        # Reject snippets that read like article intros
        for pattern in self.NON_COMPANY_SNIPPET_PATTERNS:
            if re.search(pattern, snippet, re.IGNORECASE):
                print(f"[Filter] Rejected by snippet pattern '{pattern}': {name}")
                return False

        # Must have at least 2 words in name (but not too long like articles)
        name_words = name.split()
        if len(name_words) < 2 and len(name) < 5:
            print(f"[Filter] Rejected - too few words: {name}")
            return False
        
        # Reject if name is too long (articles often have long titles, companies don't)
        # Most real company names are under 80 chars
        if len(name) > 100:
            print(f"[Filter] Rejected - name too long ({len(name)} chars): {name}")
            return False

        # Reject if name ends with a year
        if re.search(r'\b(19|20)\d{2}\b', name):
            print(f"[Filter] Rejected - ends with year: {name}")
            return False
        
        # Reject common report/publication patterns
        if re.search(r'\breport\b|\bindex\b|\bsurvey\b|\bstudy\b|\bpaper\b|\bguide\b|\bbook\b|\bmagazine\b|\banalysis\b', name):
            print(f"[Filter] Rejected - publication pattern: {name}")
            return False
        
        # Reject if website is a news site
        news_sites = [
            r'wealthprofessional\.ca', r'forbes\.com', r'techcrunch\.com',
            r'venturebeat\.com', r'medium\.com', r'linkedin\.com/pulse',
            r'news\.', r'press\.', r'blog\.', r'article', r'magazine',
            r'wealthprofessional',
        ]
        for news_pattern in news_sites:
            if re.search(news_pattern, website):
                print(f"[Filter] Rejected - news website '{website}': {name}")
                return False

        print(f"[Filter] ACCEPTED: {name}")
        return True

    def _is_placeholder_contact(self, name: str, email: str) -> bool:
        name_l = (name or "").strip().lower()
        email_l = (email or "").strip().lower()
        placeholder_names = {
            "john doe",
            "jane doe",
            "primary decision maker",
            "contact person",
            "sample name",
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
        cleaned: List[Dict[str, Any]] = []
        for d in decision_makers:
            name = d.get("name", "")
            email = d.get("email", "")
            if self._is_placeholder_contact(name, email):
                continue
            cleaned.append(d)

        # If we don't have trusted names, keep role-level contacts (authentic, non-fabricated)
        if not cleaned:
            cleaned = [
                {
                    "id": f"d{idx+1}-1",
                    "role": "Chief Technology Officer",
                    "department": "Technology",
                    "relevance_reason": "Owns technology strategy and AI adoption roadmap.",
                    "name": "",
                    "email": "",
                    "email_confidence": "inferred",
                    "linkedin_url": "",
                },
                {
                    "id": f"d{idx+1}-2",
                    "role": "Chief Operating Officer",
                    "department": "Operations",
                    "relevance_reason": "Drives process efficiency and transformation initiatives.",
                    "name": "",
                    "email": "",
                    "email_confidence": "inferred",
                    "linkedin_url": "",
                },
            ]
        return cleaned

    def _extract_domain(self, website: str) -> str:
        if not website:
            return ""
        try:
            netloc = urlparse(website).netloc or website
            return netloc.replace("www.", "").strip().lower()
        except Exception:
            return ""

    def _infer_email(self, name: str, domain: str) -> tuple[str, str]:
        """
        Infer a likely corporate email using common patterns.

        Returns (email, pattern_description). If no reasonable pattern
        can be inferred, returns ("", "").
        """
        if not name or not domain:
            return "", ""
        parts = [p for p in re.split(r"\s+", name.strip()) if p]
        if len(parts) < 2:
            return "", ""
        first = re.sub(r"[^a-zA-Z]", "", parts[0]).lower()
        last = re.sub(r"[^a-zA-Z]", "", parts[-1]).lower()
        if not first or not last:
            return "", ""

        # Try multiple email patterns in order of likelihood
        patterns = [
            (f"{first}.{last}@{domain}", "first.last@company-domain"),
            (f"{first}{last}@{domain}", "firstlast@company-domain"),
            (f"{first[0]}{last}@{domain}", "f.last@company-domain"),
            (f"{first}@{domain}", "first@company-domain"),
        ]
        
        # Return the primary pattern (first.last@domain)
        email = patterns[0][0]
        pattern = patterns[0][1]
        return email, pattern
    
    def _generate_alternative_email_patterns(self, name: str, domain: str) -> List[tuple[str, str]]:
        """
        Generate alternative email patterns for a contact.
        Returns list of (email, pattern_description) tuples.
        """
        if not name or not domain:
            return []
        
        parts = [p for p in re.split(r"\s+", name.strip()) if p]
        if len(parts) < 2:
            return []
        
        first = re.sub(r"[^a-zA-Z]", "", parts[0]).lower()
        last = re.sub(r"[^a-zA-Z]", "", parts[-1]).lower()
        if not first or not last:
            return []
        
        patterns = [
            (f"{first}.{last}@{domain}", "first.last@company-domain"),
            (f"{first}{last}@{domain}", "firstlast@company-domain"),
            (f"{first[0]}.{last}@{domain}", "f.last@company-domain"),
            (f"{first}_{last}@{domain}", "first_last@company-domain"),
            (f"{last}.{first}@{domain}", "last.first@company-domain"),
        ]
        
        return patterns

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

    def _looks_like_name(self, raw: str) -> bool:
        # Accept "Jane Smith", "John A. Doe", reject long/non-human strings
        s = raw.strip()
        if len(s) < 4 or len(s) > 40:
            return False
        if "|" in s or ":" in s or "/" in s:
            return False
        if not re.match(r"^[A-Za-z][A-Za-z\.\-'\s]+$", s):
            return False
            
        # Ignore common job titles that often leak into name fields
        job_titles = {
            "hr", "manager", "ceo", "cto", "coo", "vp", "director", "head of", "recruitment",
            "leadership", "team", "executive", "officer", "specialist", "engineer"
        }
        lowered = s.lower()
        if any(f"{title}" == lowered or lowered.startswith(f"{title} ") or f" {title}" in lowered for title in job_titles):
            return False

        tokens = [t for t in s.split() if t]
        return 2 <= len(tokens) <= 4

    def _extract_contacts_with_llm(
        self, 
        company_name: str, 
        search_results: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Use LLM to extract actual names and roles from search result snippets."""
        if not search_results:
            return []
            
        snippets = []
        for r in search_results:
            snippets.append(f"TITLE: {r.get('title')}\nSNIPPET: {r.get('snippet')}\nURL: {r.get('link')}")
            
        combined_snippets = "\n---\n".join(snippets[:10])
        
        prompt = f"""
You are an expert at identifying company leadership from search results.
COMPANY: {company_name}

SEARCH RESULTS:
{combined_snippets}

Your task: Extract names and roles of decision-makers (CEO, CTO, VP, Directors, etc.) for {company_name}.
ONLY extract people where you have a clear NAME and a ROLE.

For EACH person found, return a JSON object with:
{{
  "name": "Full Name",
  "role": "Job Title",
  "linkedin_url": "linkedin profile url if found",
  "confidence": "high|medium"
}}

Return ONLY a JSON array. If no clear names found, return [].

CRITICAL: The "name" field MUST be a real person's name (e.g. "Jane Smith"). 
DO NOT put job titles like "HR Manager", "CEO", or "Director" in the "name" field.
Focus on results that are likely from LinkedIn or company leadership pages.
"""
        try:
            from app.services.ollama_service import ollama_service
            raw = ollama_service.generate_text(prompt)
            contacts = json.loads(raw)
            if not isinstance(contacts, list):
                contacts = [contacts]
            return contacts
        except Exception as e:
            print(f"[AIAgents] Error extracting contacts with LLM: {e}")
            return []

    def _extract_decision_makers_from_web(
        self,
        company_name: str,
        website: str,
        results: List[Dict[str, Any]],
        idx: int,
    ) -> List[Dict[str, Any]]:
        domain = self._extract_domain(website)
        found: List[Dict[str, Any]] = []
        seen = set()

        for r in results:
            title = r.get("title", "")
            link = r.get("link", "")
            snippet = r.get("snippet", "")
            text = f"{title} {snippet}"

            # Try parsing common LinkedIn title pattern: "Name - Role - Company | LinkedIn"
            candidate_name = ""
            if " - " in title:
                first = title.split(" - ")[0].strip()
                if self._looks_like_name(first):
                    candidate_name = first

            role = self._role_from_text(text)
            if role == "Senior Leadership" and "linkedin.com/in" not in link.lower():
                continue

            email = ""
            pattern_desc = ""
            if candidate_name and domain:
                email, pattern_desc = self._infer_email(candidate_name, domain)
            key = (candidate_name.lower(), role.lower(), link.lower())
            if key in seen:
                continue
            seen.add(key)

            found.append(
                {
                    "id": f"d{idx+1}-{len(found)+1}",
                    "role": role,
                    "department": "Executive",
                    "relevance_reason": (
                        f"Likely decision-maker for AI initiatives at {company_name}."
                        + (f" Email inferred using pattern '{pattern_desc}'." if email and pattern_desc else "")
                    ),
                    "name": candidate_name,
                    "email": email,
                    "email_pattern": pattern_desc if email else "",
                    "is_email_original": "false" if email else "true",
                    "email_confidence": "pattern-based" if email else "inferred",
                    "linkedin_url": link if "linkedin.com/in" in link.lower() else "",
                }
            )

        return found[:5]

    def _build_graph(self):
        workflow = StateGraph(AgentState)

        # Add nodes
        workflow.add_node("lead_discovery_agent", self.lead_discovery_agent)
        workflow.add_node("lead_qualification_agent", self.lead_qualification_agent)
        workflow.add_node("contact_identification_agent", self.contact_identification_agent)
        workflow.add_node("outreach_agent", self.outreach_agent)

        # Add edges
        workflow.add_edge("lead_discovery_agent", "lead_qualification_agent")
        workflow.add_edge("lead_qualification_agent", "contact_identification_agent")
        workflow.add_edge("contact_identification_agent", "outreach_agent")
        workflow.add_edge("outreach_agent", END)

        # Set entry point
        workflow.set_entry_point("lead_discovery_agent")

        return workflow.compile()

    def lead_discovery_agent(self, state: AgentState) -> AgentState:
        """Agent for discovering TARGET CUSTOMER leads (companies needing AI solutions, not AI vendors)"""
        task_data = state["results"].get("discovery_request", {})
        industry = task_data.get("industry", "")
        geography = task_data.get("geography", "")
        size = task_data.get("size", "")
        service_types = task_data.get("service_types", []) or []
        intent_signal = task_data.get("intent_signal", "Any")
        limit = int(task_data.get("limit", 10))

        # Build query targeting companies that NEED AI solutions (not AI vendors)
        # Focus on growth signals: hiring, expansion, new funding
        services_fragment = (
            f" for {', '.join(service_types)}" if service_types else ""
        )
        
        # Simplify query targeting (remove over-restrictive terms like "Mid-Market" or "looks to adopt")
        # These are better handled during qualification/extraction rather than search.
        query = (
            f"{industry} companies in {geography} "
            f"(hiring OR expansion OR funding OR new OR growth) "
            f"-\"AI consulting\" -\"AI service\" -\"vendor\""
        )
        print(f"[AIAgents] lead_discovery_agent REFINED query='{query}'")

        def _dedupe(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
            seen = set()
            out = []
            for c in items:
                key = (
                    (c.get("name", "") or "").strip().lower(),
                    (c.get("website", "") or "").strip().lower(),
                )
                if not key[0]:
                    continue
                if key in seen:
                    continue
                seen.add(key)
                out.append(c)
            return out

        countries = [c.strip() for c in (geography or "").split(",") if c.strip()]
        companies: List[Dict[str, Any]] = []

        # Search each country separately to avoid API errors and get better filtering
        # Use targeted query with growth signals, not abstract "AI adoption"
        if countries:
            per_country_limit = max(3, (limit // len(countries)) + 2)
            for country in countries:
                # Use simpler growth signal query for each country
                country_query = f"{industry} companies {country} (hiring OR expansion OR new)"
                print(
                    "[AIAgents] lead_discovery_agent per-country query="
                    f"'{country_query}'"
                )
                country_results = serper_service.search_companies(
                    country_query, limit=per_country_limit
                )
                companies.extend(country_results)
                companies = _dedupe(companies)
                if len(companies) >= limit:
                    break

        # Fallback: Try one more country or broader search if not enough results
        if len(companies) < limit:
            # Try a simple fallback per country if we have very few results
            if countries and len(companies) < limit // 2:
                for country in countries[:1]:  # Try at least the first country again
                    simple_query = f"{industry} {country}"
                    print(f"[AIAgents] Fallback simple query: '{simple_query}'")
                    fallback_results = serper_service.search_companies(simple_query, limit=limit)
                    companies.extend(fallback_results)
                    companies = _dedupe(companies)
                    if len(companies) >= limit:
                        break

        # STEP 1: Use Serper search results directly as company candidates
        # To keep the workflow fast and reliable, we avoid heavy per-result LLM extraction here.
        print(
            f"[AIAgents] STEP 1: Using {len(companies)} Serper results as company candidates "
            f"(no batch LLM extraction)"
        )

        # If we still have fewer results than requested, try one lightweight extra search
        if len(companies) < limit and countries:
            for country in countries[:1]:
                additional_query = f"{industry} {country} new"
                print(f"[AIAgents] Additional lightweight query: '{additional_query}'")
                additional = serper_service.search_companies(additional_query, limit=limit * 2)
                companies.extend(additional)
                companies = _dedupe(companies)
                if len(companies) >= limit:
                    break

        # Convert Serper results into the simple company format used by downstream agents.
        discovered_companies: List[Dict[str, Any]] = []
        for comp in companies[:limit]:
            name = (comp.get("name") or comp.get("title") or "").strip()
            if not name:
                continue
            snippet = comp.get("snippet", "") or ""
            url = comp.get("website") or comp.get("link") or ""
            website_host = ""
            if url:
                try:
                    website_host = url.split("//", 1)[-1].split("/", 1)[0]
                except Exception:
                    website_host = url

            discovered_companies.append(
                {
                    "name": name,
                    "snippet": snippet,
                    "link": url,
                    "website": website_host,
                }
            )

        state["results"]["discovered_companies"] = discovered_companies
        state["results"]["extracted_companies"] = discovered_companies
        state["messages"].append(
            {
                "role": "assistant",
                "content": f"Mined {len(discovered_companies)} companies directly from {len(companies)} search results",
            }
        )
        print(
            "[AIAgents] lead_discovery_agent STEP 1 complete: "
            f"{len(discovered_companies)} companies ready for qualification"
        )
        return state

    def lead_qualification_agent(self, state: AgentState) -> AgentState:
        """
        Agent for qualifying leads based on signals.
        Produces structured intelligence used by the frontend.
        """
        companies = state["results"].get("discovered_companies", [])
        qualified_leads: List[Dict[str, Any]] = []

        for idx, company in enumerate(companies):
            name = company.get("name", "")
            snippet = company.get("snippet", "")
            task_data = state["results"].get("discovery_request", {})
            service_types = task_data.get("service_types", []) or []
            intent_signal = task_data.get("intent_signal", "Any")
            strict_sources_only = bool(task_data.get("strict_sources_only", True))

            prompt = f"""
You are an AI sales research analyst specializing in identifying automation opportunities for businesses.
Your goal is to find companies ready for AI-driven business process automation.

Analyze the following company and return ONLY a JSON object.

Company name: {name}
Context: {snippet}
Industry automation focus: {", ".join(service_types) if service_types else "Business process automation"}
Intent signal preference: {intent_signal}
Public-sources-only mode: {"enabled" if strict_sources_only else "disabled"}

PRIORITY: This company appears ready for automation if they are:
- Growing (hiring, expanding, receiving funding)
- NOT an AI/consulting vendor (actual operating business)
- In a traditional industry needing digital transformation
- Likely dealing with manual processes that AI can optimize

Return JSON with the following structure:
{{
  "priority": "High" | "Medium" | "Exploratory",
  "mql_score": number,  // 0-100 (higher if they show growth + non-tech focus)
  "mql_tag": "Cold Lead" | "Warm Lead" | "High-Intent Prospect",
  "outreach_angle": string,  // How to position your automation/AI solution
  "signals": [  // Growth & readiness signals: hiring, expansion, funding, new services
    {{"id": "s1", "type": "hiring|announcement|blog|news|expansion|funding", "title": string, "description": string, "source": string, "date": string, "strength": "strong|moderate|weak"}}
  ],
  "decision_makers": [
    {{"id": "d1", "role": string, "department": string, "relevance_reason": string, "name": string, "email": string, "email_confidence": "verified|inferred|pattern-based", "linkedin_url": string}}
  ],
  "suggested_use_cases": [
    {{"id": "u1", "title": string, "description": string, "relevance": number}}
    // Examples: Process automation, workflow optimization, customer service automation, data processing, report generation
  ]
}}

Only return valid JSON, no explanation.
Do NOT use dummy names like John Doe or Jane Doe. If a real person name is unknown, leave name empty and provide only role-level contact.
Focus on practical automation opportunities for this company's business operations.
"""

            raw = ollama_service.generate_text(prompt)

            # Safe defaults
            priority = "Medium"
            mql_score = 70.0
            mql_tag = "Warm Lead"
            outreach_angle = (
                "AI-discovered opportunity lead. Use this lead as a starting point and refine with your own research."
            )
            signals: List[Dict[str, Any]] = []
            decision_makers: List[Dict[str, Any]] = []
            use_cases: List[Dict[str, Any]] = []

            try:
                data = json.loads(raw)
                priority = data.get("priority", priority)
                mql_score = float(data.get("mql_score", mql_score))
                mql_tag = data.get("mql_tag", mql_tag)
                outreach_angle = data.get("outreach_angle", outreach_angle)
                signals = data.get("signals", []) or []
                decision_makers = data.get("decision_makers", []) or []
                use_cases = data.get("suggested_use_cases", []) or []
            except Exception as e:
                # If parsing fails, keep defaults but log for debugging
                print(f"[AIAgents] Failed to parse qualification JSON for {name}: {e}")

            # Remove fabricated placeholder contacts and keep authentic/role-level contacts only.
            decision_makers = self._sanitize_decision_makers(decision_makers, idx)

            if not use_cases:
                use_cases = [
                    {
                        "id": f"u{idx+1}",
                        "title": "AI Process Optimization",
                        "description": "Use AI automation and analytics to reduce manual workload and improve decision speed.",
                        "relevance": 75,
                    }
                ]

            if not signals:
                signals = [
                    {
                        "id": f"s{idx+1}",
                        "type": "news",
                        "title": "Potential AI modernization opportunity",
                        "description": (snippet or "Public information indicates room for digital/AI optimization.")[:300],
                        "source": "Web Research",
                        "date": "2026-03-05",
                        "strength": "moderate",
                    }
                ]

            qualified_leads.append(
                {
                    "company": company,
                    "priority": priority,
                    "mql_score": mql_score,
                    "mql_tag": mql_tag,
                    "outreach_angle": outreach_angle,
                    "signals": signals,
                    "decision_makers": decision_makers,
                    "suggested_use_cases": use_cases,
                }
            )

        state["results"]["qualified_leads"] = qualified_leads
        state["messages"].append(
            {
                "role": "assistant",
                "content": f"Qualified {len(qualified_leads)} leads with structured intelligence",
            }
        )
        return state

    def contact_identification_agent(self, state: AgentState) -> AgentState:
        """Agent for identifying key contacts using LinkedIn enrichment + web search"""
        qualified_leads = state["results"].get("qualified_leads", [])
        contacts = []

        for idx, lead in enumerate(qualified_leads):
            company_name = lead["company"].get("name", "")
            website = lead["company"].get("website", "")
            domain = self._extract_domain(website)

            # Step 1: Use LinkedIn service for structured profile search
            linkedin_profiles = linkedin_service.search_linkedin_profiles(
                company_name=company_name,
                role_keywords=["CTO", "CEO", "COO", "Head of Data", "VP"],
                limit=3,
            )
            
            # Step 2: Also use SERPER web search and LLM extraction
            query = (
                f'"{company_name}" (CEO OR CTO OR COO OR "Head of" OR VP) '
                f'(site:linkedin.com/in OR leadership OR team)'
            )
            web_results = serper_service.search_web(query, limit=10)
            
            # Use robust LLM extraction for web results
            llm_extracted = self._extract_contacts_with_llm(company_name, web_results)
            
            # Step 3: Merge LinkedIn profiles with LLM-extracted contacts
            enriched_contacts = []
            seen_identifiers = set() # (name, role) or (linkedin_url)
            
            def _add_contact(c_name, c_role, c_url, c_reason):
                if not c_name or not domain:
                    return
                
                # Ensure it looks like a real name, not a role
                if not self._looks_like_name(c_name):
                    return
                
                # Dedupe
                slug = f"{c_name.lower()}-{c_role.lower()}"
                if slug in seen_identifiers or (c_url and c_url in seen_identifiers):
                    return
                
                email, pattern = self._infer_email(c_name, domain)
                if not email:
                    return # Skip if we can't even get a pattern
                
                enriched_contacts.append({
                    "id": f"d{idx+1}-{len(enriched_contacts)+1}",
                    "role": c_role or "Senior Leadership",
                    "department": "Executive",
                    "relevance_reason": c_reason,
                    "name": c_name,
                    "email": email,
                    "email_pattern": pattern,
                    "is_email_original": "false",
                    "email_confidence": "pattern-based",
                    "linkedin_url": c_url,
                })
                
                seen_identifiers.add(slug)
                if c_url:
                    seen_identifiers.add(c_url)

            # Add LinkedIn profiles from dedicated service
            for profile in linkedin_profiles:
                _add_contact(
                    profile.get("name"),
                    profile.get("role"),
                    profile.get("linkedin_url"),
                    f"LinkedIn profile found for {company_name} decision-maker."
                )
                
            # Add LLM-extracted contacts from broader web results
            for contact in llm_extracted:
                _add_contact(
                    contact.get("name"),
                    contact.get("role"),
                    contact.get("linkedin_url"),
                    f"Leadership contact identified from web research for {company_name}."
                )

            # Use simple extraction as last resort if still empty
            if not enriched_contacts:
                web_contacts = self._extract_decision_makers_from_web(
                    company_name, website, web_results, idx
                )
                for wc in web_contacts:
                    _add_contact(
                        wc.get("name"),
                        wc.get("role"),
                        wc.get("linkedin_url"),
                        wc.get("relevance_reason")
                    )

            if enriched_contacts:
                lead["decision_makers"] = enriched_contacts[:5]  # Limit to top 5

            contacts.append({
                "company": company_name,
                "potential_contacts": lead.get("decision_makers", [])
            })

        # Persist enriched contacts back into qualified leads so /discover returns them.
        state["results"]["qualified_leads"] = qualified_leads
        state["results"]["identified_contacts"] = contacts
        state["messages"].append({"role": "assistant", "content": f"Identified contacts for {len(contacts)} companies using LinkedIn + web search + email pattern generation"})
        return state

    def outreach_agent(self, state: AgentState) -> AgentState:
        """Agent for generating outreach emails"""
        contacts = state["results"].get("identified_contacts", [])
        outreach_emails = []
        
        for contact in contacts:
            company = contact["company"]
            contact_info = contact["potential_contacts"]
            
            prompt = f"""
            Generate a personalized outreach email for {company}.
            Contact info: {contact_info}
            
            Make it professional, mention AI leads mining, and include a call to action.
            Subject and body.
            """
            
            response = ollama_service.generate_text(prompt)
            
            # Parse subject and body (simplified)
            lines = response.split('\n')
            subject = lines[0] if lines else "AI Leads Mining Opportunity"
            body = '\n'.join(lines[1:]) if len(lines) > 1 else response
            
            outreach_emails.append({
                "company": company,
                "subject": subject,
                "body": body,
                "mql_score": 75.0  # calculated score
            })
        
        state["results"]["outreach_emails"] = outreach_emails
        state["messages"].append({"role": "assistant", "content": f"Generated {len(outreach_emails)} outreach emails"})
        return state

    def run_workflow(self, initial_state: AgentState) -> Dict[str, Any]:
        """Run the complete AI workflow"""
        result = self.graph.invoke(initial_state)
        return result["results"]

ai_agents = AIAgents()