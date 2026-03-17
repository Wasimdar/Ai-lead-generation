"""
Production-grade Company Validator.

Key improvements over previous version:
1. Subdomain-aware blocking: jobs.company.com rejected, company.com/careers is fine
2. Robust LLM JSON extraction via regex — no more Unterminated string / Extra data errors
3. Tight LLM prompt — no "company careers page = valid" loophole
4. Confidence threshold 0.70 (was 0.50 — too permissive)
5. Constants exported so SerperService can import them for pre-validation
"""

import re
import json
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse
from typing import Optional, Dict, Tuple

from app.services.ollama_service import query_ollama


# ---------------------------------------------------------------------------
# Exported constants — imported by SerperService for fast pre-validation
# ---------------------------------------------------------------------------

CAREERS_SUBDOMAIN_RE = re.compile(
    r"^(jobs|careers|hiring|apply|talent|recruit|vacancies|work)\.",
    re.IGNORECASE,
)

BLOCKLIST_DOMAINS = {
    # Job boards
    "indeed.com", "glassdoor.com", "monster.com", "ziprecruiter.com",
    "careerbuilder.com", "simplyhired.com", "dice.com",
    "hired.com", "wellfound.com", "angel.co", "jobbank.gc.ca",
    "healthcarejobs.ca", "naukri.com", "reed.co.uk", "totaljobs.com",
    "nhstaffing.ca",
    # Directories / review sites
    "crunchbase.com", "zoominfo.com", "apollo.io", "g2.com",
    "capterra.com", "trustpilot.com", "yelp.com",
    "builtin.com", "clutch.co", "goodfirms.co",
    # News / media
    "wikipedia.org", "bloomberg.com", "reuters.com", "forbes.com",
    "techcrunch.com", "businessinsider.com", "wsj.com",
    "nytimes.com", "ft.com", "axios.com", "theciotimes.com",
    # ATS / recruitment platforms (not the company itself)
    "workday.com", "lever.co", "greenhouse.io", "ashbyhq.com",
    "myworkdayjobs.com", "icims.com", "taleo.net",
    # Social
    "linkedin.com", "twitter.com", "facebook.com",
}

LISTING_TITLE_KEYWORDS = [
    "top ", "list of", "best ", "companies in", "jobs in", "careers in",
    "job board", "job listings", "job search", "vacancies", "directory",
    "database", "comparison", "review", "rankings", "wikipedia",
    "recruitment agency", "staffing agency",
]

VENDOR_DISQUALIFIERS = [
    "staffing", "recruitment agency", "talent solutions",
    "hiring platform", "job board", "outsourcing",
]


# ---------------------------------------------------------------------------
# URL helper functions — exported so SerperService can use them
# ---------------------------------------------------------------------------

def _root_domain(url: str) -> str:
    try:
        netloc = urlparse(url).netloc or ""
        return re.sub(r"^www\.", "", netloc).lower()
    except Exception:
        return ""


def _subdomain(url: str) -> str:
    try:
        netloc = urlparse(url).netloc or ""
        parts = re.sub(r"^www\.", "", netloc).lower().split(".")
        return parts[0] if len(parts) > 2 else ""
    except Exception:
        return ""


def _homepage_url(url: str) -> str:
    """Return scheme + root domain (strips careers subdomain if present)."""
    try:
        parsed = urlparse(url)
        scheme = parsed.scheme or "https"
        netloc = re.sub(r"^www\.", "", parsed.netloc or "").lower()
        parts = netloc.split(".")
        if len(parts) > 2 and CAREERS_SUBDOMAIN_RE.match(parts[0] + "."):
            netloc = ".".join(parts[1:])
        return f"{scheme}://{netloc}"
    except Exception:
        return ""


# ---------------------------------------------------------------------------
# Validator
# ---------------------------------------------------------------------------

class CompanyValidator:
    """
    Multi-signal, LLM-backed company validator for B2B lead discovery.

    Pipeline:
      1. URL-level fast reject  (blocklist, careers subdomain)
      2. Homepage fetch          (always fetches root domain, not subdomain)
      3. Company name extraction
      4. Signal extraction       (about/products/contact/job-density)
      5. LLM classification      (strict prompt, robust JSON via regex)
      6. Heuristic fallback      (if LLM unavailable)
      7. Confidence gate         (>= 0.70)
    """

    MIN_CONFIDENCE = 0.70

    def __init__(self):
        self._cache: Dict[str, Optional[Dict]] = {}

    # --- Step 1: URL-level checks ---

    def _fast_reject(self, url: str) -> Tuple[bool, str]:
        root = _root_domain(url)
        if not root:
            return True, "Cannot parse domain"
        for blocked in BLOCKLIST_DOMAINS:
            if root == blocked or root.endswith("." + blocked):
                return True, f"Blocklisted: {blocked}"
        sub = _subdomain(url)
        if sub and CAREERS_SUBDOMAIN_RE.match(sub + "."):
            return True, f"Careers subdomain: {sub}"
        return False, ""

    # --- Step 2: Fetch ---

    def _fetch(self, url: str) -> Optional[str]:
        try:
            resp = requests.get(
                url, timeout=6,
                headers={"User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 Chrome/122.0.0.0 Safari/537.36"
                )},
                allow_redirects=True,
            )
            return resp.text if resp.status_code == 200 else None
        except Exception as e:
            print(f"[CompanyValidator] Fetch failed for {url}: {e}")
            return None

    # Generic page-name tokens that should never be used as company names
    _GENERIC_NAMES = frozenset({
        "home", "homepage", "welcome", "index", "main", "default",
        "page", "site", "web", "untitled", "about", "about us",
        "contact", "contact us", "services", "products", "news",
        "blog", "login", "sign in", "register",
    })

    # English filler words that indicate a string is a sentence/tagline, not a company name
    _SENTENCE_WORDS = frozenset({
        "a", "an", "the", "is", "are", "was", "we", "our", "us", "to",
        "of", "and", "for", "in", "on", "at", "with", "by", "this",
        "that", "plans", "insurance", "solutions", "pioneer", "leader",
        "dedicated", "providing", "helping", "delivering","group", "technologies", "solutions", "health",
    })

    # --- Step 3: Name extraction ---

    @staticmethod
    def _looks_like_sentence(name: str) -> bool:
        """Return True if the string looks like a tagline/description rather than a company name."""
        # Strip "Welcome to " prefix first
        cleaned = re.sub(r"^welcome\s+to\s+", "", name.strip(), flags=re.IGNORECASE)
        words = cleaned.lower().split()
        if len(words) >= 5:
            # More than 4 words → probably a sentence
            return True
        if len(words) >= 3:
            # 3–4 word string: check if majority are filler/descriptive words
            filler_count = sum(1 for w in words if w in CompanyValidator._SENTENCE_WORDS)
            return filler_count >= 2
        return False

    @classmethod
    def _sanitize_name(cls, raw: str) -> Optional[str]:
        """
        Clean a raw string into a usable company name.
        - Strip 'Welcome to ' prefix
        - Take part before ':' when the right side is a tagline
        - Reject sentences/descriptions
        - Reject generic page tokens
        """
        name = raw.strip()

        # Strip "Welcome to " prefix
        name = re.sub(r"^welcome\s+to\s+", "", name, flags=re.IGNORECASE).strip()

        # Split on ':' separator — take part before ':' if right side has 2+ words
        if ":" in name:
            left, _, right = name.partition(":")
            if len(right.strip().split()) >= 2:
                name = left.strip()

        if not name or len(name) <= 2 or len(name) >= 80:
            return None
        if name.lower() in cls._GENERIC_NAMES:
            return None
        if cls._looks_like_sentence(name):
            return None
        return name

    def _best_name_from_parts(self, parts: list) -> Optional[str]:
        """
        Pick the best company-name segment from title/og:title splits.
        Sanitizes each part, then prefers the shortest clean candidate
        (shortest proper name is usually the brand, e.g. 'McKesson' over 'McKesson Canada Welcome').
        """
        candidates = []
        for p in parts:
            cleaned = self._sanitize_name(p)
            if cleaned:
                candidates.append(cleaned)
        if not candidates:
            return None
        # Prefer shorter names — less likely to be taglines
        return min(candidates, key=len)

    def _extract_name(self, html: str, domain: str="") -> Optional[str]:
        try:
            soup = BeautifulSoup(html, "html.parser")

            # og:site_name is the most reliable — take it directly
            el = soup.find("meta", {"property": "og:site_name"})
            if el and el.get("content", "").strip():
                name = self._sanitize_name(el["content"])
                if name:
                    return name

            # og:title and application-name: split on separators, sanitize, pick best
            for tag, attr in [
                ("meta", {"property": "og:title"}),
                ("meta", {"name": "application-name"}),
            ]:
                el = soup.find(tag, attr)
                if el and el.get("content", "").strip():
                    parts = [p.strip() for p in re.split(r"\s*[|\-–—]\s*", el["content"]) if p.strip()]
                    name = self._best_name_from_parts(parts)
                    if name:
                        return name

            # <title> tag fallback: split on separators, sanitize, pick best
            if soup.title and soup.title.text:
                parts = [p.strip() for p in re.split(r"\s*[|\-–—]\s*", soup.title.text) if p.strip()]
                name = self._best_name_from_parts(parts)
                if name:
                    return name

            if domain:
                    brand = domain.split(".")[0]  # "mckesson" from "mckesson.ca"
                    name = brand.replace("-", " ").title()  # "Mckesson"
                    if name and name.lower() not in self._GENERIC_NAMES:
                        return name
            return None
            # <h1> tag fallback: take text directly
        except Exception:
            pass
        return None

    # --- Step 4: Signal extraction ---

    def _extract_signals(self, html: str) -> Dict:
        signals = {"has_about": False, "has_products": False, "has_contact": False,
                   "is_job_listing": False, "job_density": 0.0}
        try:
            soup = BeautifulSoup(html, "html.parser")
            text = soup.get_text(separator=" ", strip=True).lower()
            signals["has_about"] = any(k in text for k in ["about us", "our story", "who we are", "mission"])
            signals["has_products"] = any(k in text for k in ["our products", "our services", "solutions", "platform"])
            signals["has_contact"] = any(k in text for k in ["contact us", "get in touch", "email us"])
            job_hits = sum(1 for t in ["apply now", "job opening", "open position", "submit application", "view all jobs"] if t in text)
            signals["is_job_listing"] = job_hits >= 3
            signals["job_density"] = round(job_hits / max(len(text.split()), 1) * 1000, 3)
        except Exception:
            pass
        return signals

    # --- Step 5: LLM classification ---

    def _llm_classify(self, name: str, domain: str, original_url: str, signals: Dict, snippet: str) -> Tuple[Optional[bool], float, str]:
        prompt = f"""You are a strict B2B lead qualification system. Classify the entity below.

REJECT if: job board, news/media site, directory, staffing/recruitment agency, government portal, or primarily a job listing page.
ACCEPT if: real company selling products or services (healthcare, finance, manufacturing, retail, tech, etc.). Having a careers page is FINE.

Entity:
  Name: {name}
  Root domain: {domain}
  Original URL: {original_url}
  Has About/Mission: {signals.get('has_about')}
  Has Products/Services: {signals.get('has_products')}
  Has Contact: {signals.get('has_contact')}
  Is job listing page: {signals.get('is_job_listing')}
  Job density: {signals.get('job_density', 0)}
  Snippet: {snippet[:350]}

Respond ONLY with JSON, no markdown, no extra text:
{{"is_valid": true or false, "confidence": 0.0-1.0, "reason": "one sentence"}}"""

        try:
            raw = query_ollama(prompt, max_tokens=120).strip()
            # Robustly extract first {...} block regardless of surrounding text
            raw = re.sub(r"```(?:json)?", "", raw).strip()
            match = re.search(r"\{.*?\}", raw, re.DOTALL)
            if not match:
                return None, 0.0, "No JSON in LLM response"
            data = json.loads(match.group())
            return (
                bool(data.get("is_valid", False)),
                min(1.0, max(0.0, float(data.get("confidence", 0.5)))),
                str(data.get("reason", "")),
            )
        except json.JSONDecodeError as e:
            print(f"[CompanyValidator] JSON parse error for '{name}': {e}")
            return None, 0.0, f"JSON error: {e}"
        except Exception as e:
            print(f"[CompanyValidator] LLM error for '{name}': {e}")
            return None, 0.0, f"LLM error: {e}"

    # --- Step 6: Heuristic fallback ---

    def _heuristic(self, signals: Dict) -> Tuple[bool, float, str]:
        if signals.get("is_job_listing"):
            return False, 0.80, "Page is a job listing page"
        if signals.get("job_density", 0) > 5:
            return False, 0.75, "High job keyword density"
        if signals.get("has_about") and signals.get("has_products"):
            return True, 0.75, "Has About + Products/Services"
        if signals.get("has_about") or signals.get("has_products"):
            return True, 0.62, "Partial company signals"
        return False, 0.55, "Insufficient company signals"

    # --- Public API ---

    def validate(self, url: str) -> Optional[Dict]:
        if not url:
            return None
        if url in self._cache:
            return self._cache[url]

        def _reject(msg: str):
            print(f"[CompanyValidator] ✗ Rejected ({msg}): {url}")
            self._cache[url] = None
            return None

        # Step 1
        blocked, reason = self._fast_reject(url)
        if blocked:
            return _reject(reason)

        # Step 2: always fetch root homepage (not careers subdomain)
        homepage = _homepage_url(url)
        if not homepage:
            return _reject("Cannot build homepage URL")
        html = self._fetch(homepage)
        if not html:
            print(f"[CompanyValidator] Could not fetch {homepage}")
            self._cache[url] = None
            return None

        # Step 3
        name = self._extract_name(html)
        if not name:
            return _reject("Cannot extract company name")

        # Step 4
        signals = self._extract_signals(html)
        snippet = BeautifulSoup(html, "html.parser").get_text(separator=" ", strip=True)[:450]

        # Step 5
        root = _root_domain(url)
        is_valid, confidence, reason = self._llm_classify(name, root, url, signals, snippet)

        # Step 6 fallback
        if is_valid is None:
            print(f"[CompanyValidator] LLM unavailable for '{name}' — using heuristics")
            is_valid, confidence, reason = self._heuristic(signals)
            reason = f"Heuristic: {reason}"
        else:
            reason = f"LLM: {reason}"

        # Step 7: confidence gate
        if is_valid and confidence >= self.MIN_CONFIDENCE:
            result = {"name": name, "website": homepage, "confidence": round(confidence, 2), "reason": reason}
            self._cache[url] = result
            print(f"[CompanyValidator] ✓ Validated: {name} ({homepage}) [conf={confidence:.2f}]")
            return result

        print(f"[CompanyValidator] ✗ Rejected: {name} ({homepage}) — {reason} [conf={confidence:.2f}]")
        self._cache[url] = None
        return None

    def clear_cache(self):
        self._cache.clear()


company_validator = CompanyValidator()