import requests
from urllib.parse import urlparse
from app.config import settings

class SerperService:
    def __init__(self):
        self.api_key = settings.serper_api_key
        self.base_url = "https://google.serper.dev/search"

    def search_companies(self, query: str, limit: int = 10) -> list:
        """Search for companies using SERPER API.

        NOTE:
        - This method is used in core lead discovery flows. If Serper returns an error
          (e.g. 400 Bad Request for invalid / missing API key), we do NOT want to
          crash the entire FastAPI request with an unhandled HTTPError.
        - Instead, we log the problem in detail and return an empty list so that
          the higher-level workflow can decide how to respond (typically surfacing
          a clear "no companies discovered" message to the user).
        """
        # Pull a larger candidate set, then filter down. If we ask Serper for only
        # `limit` results, strict filtering can easily drop everything.
        candidate_num = max(limit * 5, 10)
        payload = {
            "q": query,
            "num": candidate_num,
            "type": "search",
        }
        headers = {
            "X-API-KEY": self.api_key,
            "Content-Type": "application/json",
        }

        print(
            f"[SerperService] Calling Serper with query='{query}', "
            f"limit={limit}, api_key_present={bool(self.api_key)}"
        )

        try:
            response = requests.post(self.base_url, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()
        except Exception as e:
            # Log as much context as possible to help debug misconfiguration or API issues.
            status = getattr(e.response, "status_code", None) if hasattr(e, "response") else None
            body = None
            try:
                if hasattr(e, "response") and e.response is not None:
                    body = e.response.text
            except Exception:
                body = None

            print(
                "[SerperService] Company search failed when calling Serper: "
                f"error={e}, status={status}, response_body={body}, "
                f"api_key_present={bool(self.api_key)}"
            )
            # Return empty list so upstream logic can gracefully handle "no companies".
            return []

        organic = data.get("organic", []) or []
        print(
            f"[SerperService] Serper response status={response.status_code}, "
            f"organic_results={len(organic)}"
        )

        blocked_domains = {
            "wikipedia.org",
            "builtin.com",
            "glassdoor.com",
            "cience.com",
            "linkedin.com",
            "indeed.com",
            "forbes.com",
            "crunchbase.com",
            "g2.com",
            "zoominfo.com",
            "apollo.io",
        }
        blocked_title_keywords = [
            "top ",
            "list of",
            "companies in",
            "jobs",
            "careers",
            "vacancies",
            "database",
            "directory",
            "portfolio of",
            "largest ",
            "wikipedia",
            "review",
            "comparison",
            "top companies",
        ]
        # We want end-user companies (banks, hospitals, retailers, manufacturers),
        # not service vendors, agencies, or job/recruitment platforms.
        vendor_keywords = [
            "consulting",
            "consultants",
            "recruitment",
            "staffing",
            "talent solutions",
            "hiring platform",
            "job board",
            "agency",
            "agencies",
            "development services",
            "it services",
            "outsourcing",
        ]

        def _domain(link: str) -> str:
            try:
                return (urlparse(link).netloc or "").replace("www.", "").lower()
            except Exception:
                return ""

        def _looks_like_real_company_result(title: str, snippet: str, link: str) -> bool:
            domain = _domain(link)
            t = (title or "").strip().lower()
            s = (snippet or "").strip().lower()

            if not domain:
                return False
            if any(domain.endswith(d) for d in blocked_domains):
                return False
            if any(k in t for k in blocked_title_keywords):
                return False
            if "check out this list" in s or "list of the top" in s:
                return False

            # Exclude obvious service vendors / agencies / recruitment platforms.
            combined = f"{t} {s}"
            if any(k in combined for k in vendor_keywords):
                return False

            # Must look like an entity/company mention, not a generic listing page.
            # Keep if title has brand-like pattern (contains separators often used on company pages).
            if "|" in title or " - " in title or "—" in title:
                return True

            # Otherwise allow if title is concise enough to plausibly be company name.
            return 2 <= len(title.split()) <= 8

        def _extract_company_name(title: str) -> str:
            # Common generic page titles that are NOT company names
            generic_titles = {
                "vacancies", "careers", "jobs", "about", "about us", "contact", "contact us",
                "home", "homepage", "welcome", "login", "sign up", "register", "blog", "news"
            }
            
            # Words that indicate geographic or descriptive content rather than company names
            location_descriptors = {
                "united kingdom", "northern ireland", "healthcare", "medical", "hospital",
                "clinic", "care", "services", "solutions", "systems", "group", "ltd", "limited",
                "inc", "corporation", "company", "international", "global", "worldwide"
            }
            
            # Prefer the left side of common separators: "Company | Site" or "Company - Tagline"
            for sep in ["|", " - ", " — ", ":"]:
                if sep in title:
                    parts = [p.strip() for p in title.split(sep) if p.strip()]
                    if len(parts) >= 2:
                        # If first part is a generic page title, try the second part
                        if parts[0].lower() in generic_titles:
                            return parts[1]
                        # If second part is generic, return the first
                        if parts[1].lower() in generic_titles:
                            return parts[0]
                        
                        # Score each part to determine which is more likely a company name
                        def score_part(part: str) -> int:
                            score = 0
                            lowered = part.lower()
                            
                            # Prefer shorter parts (company names are usually concise)
                            word_count = len(part.split())
                            if word_count <= 3:
                                score += 4
                            elif word_count <= 6:
                                score += 2
                            elif word_count <= 10:
                                score += 1
                            
                            # Strongly penalize parts with location/descriptor words
                            location_matches = sum(1 for desc in location_descriptors if desc in lowered)
                            score -= location_matches * 3
                            
                            # Prefer parts that look like proper names (title case, etc.)
                            if part.istitle() or part.isupper():
                                score += 1
                            
                            # Prefer parts that contain potential company indicators
                            company_indicators = ["corp", "ltd", "inc", "llc", "co", "group", "systems"]
                            if any(ind in lowered for ind in company_indicators):
                                score += 2
                            
                            return score
                        
                        scores = [(part, score_part(part)) for part in parts]
                        # Return the part with the highest score
                        best_part = max(scores, key=lambda x: x[1])[0]
                        return best_part
            
            return title.strip()

        companies = []
        fallback_candidates = []
        rejected = 0
        for result in organic:
            title = result.get("title", "")
            link = result.get("link", "")
            snippet = result.get("snippet", "")
            domain = _domain(link)

            if not _looks_like_real_company_result(title, snippet, link):
                # Keep lightweight fallback candidates when domain is usable.
                if domain and not any(domain.endswith(d) for d in blocked_domains):
                    fallback_candidates.append(
                        {
                            "name": _extract_company_name(title),
                            "website": link,
                            "snippet": snippet,
                        }
                    )
                rejected += 1
                continue

            company_name = _extract_company_name(title)
            companies.append(
                {
                    "name": company_name,
                    "website": link,
                    "snippet": snippet,
                }
            )

        print(
            f"[SerperService] Filtered organic results. accepted={len(companies)}, rejected={rejected}"
        )

        # Fallback: if strict filtering removed everything, return best-effort
        # non-blocked domains instead of empty list.
        if not companies and fallback_candidates:
            dedup = {}
            for c in fallback_candidates:
                key = (c.get("name", "").strip().lower(), c.get("website", "").strip().lower())
                if key[0] and key not in dedup:
                    dedup[key] = c
            companies = list(dedup.values())
            print(
                f"[SerperService] Fallback activated. recovered_candidates={len(companies)}"
            )

        print(f"[SerperService] Returning {len(companies[:limit])} companies to AI agents")
        return companies[:limit]

    def search_web(self, query: str, limit: int = 5) -> list:
        """
        Generic SERPER web search helper used for enrichment (contacts, signals, etc.).
        Returns simplified organic results.
        """
        payload = {
            "q": query,
            "num": limit,
            "type": "search",
        }
        headers = {
            "X-API-KEY": self.api_key,
            "Content-Type": "application/json",
        }
        try:
            print(f"[SerperService] Enrichment search query='{query}', limit={limit}")
            response = requests.post(self.base_url, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()
            organic = data.get("organic", []) or []
            return [
                {
                    "title": r.get("title", ""),
                    "link": r.get("link", ""),
                    "snippet": r.get("snippet", ""),
                }
                for r in organic[:limit]
            ]
        except Exception as e:
            print(f"[SerperService] Enrichment search failed: {e}")
            return []

serper_service = SerperService()