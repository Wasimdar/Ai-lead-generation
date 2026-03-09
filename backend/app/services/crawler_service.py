"""
Web crawler service for scraping company websites and extracting content.
Powered by Playwright for robust, JS-aware crawling.

WHY PLAYWRIGHT OVER SCRAPY
──────────────────────────
• No Twisted reactor conflicts with FastAPI/uvicorn
• Handles JavaScript-rendered pages and SPAs
• Real browser rendering — bypasses most bot-detection
• Built-in async support — integrates cleanly with FastAPI's event loop
• Handles dynamic navigation, lazy-loaded content, and client-side routing

INSTALL
───────
    pip install playwright httpx beautifulsoup4
    playwright install chromium          # one-time browser download
    playwright install-deps chromium     # system deps (Linux only)
"""

import re
import asyncio
import threading
import xml.etree.ElementTree as ET
from datetime import datetime
from typing import List, Dict, Any, Optional
from urllib.parse import urlparse, urljoin

import httpx
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright, Page, Browser, BrowserContext


# ─────────────────────────────────────────────
#  Constants
# ─────────────────────────────────────────────
RELATED_PAGE_KEYWORDS = {
    "about", "company", "services", "products", "solutions",
    "what-we-do", "team", "mission", "vision", "contact",
}

MAX_PAGES = 5
MAX_CONTENT_LENGTH = 50_000

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/122.0.0.0 Safari/537.36"
)

DENY_EXTENSIONS = {
    ".pdf", ".doc", ".docx", ".xls", ".xlsx",
    ".zip", ".tar", ".gz", ".jpg", ".jpeg",
    ".png", ".gif", ".svg", ".mp4", ".mp3", ".webp",
}


# ─────────────────────────────────────────────
#  HTML helpers
# ─────────────────────────────────────────────
def _html_to_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header"]):
        tag.decompose()
    text = soup.get_text(separator=" ")
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"[^\w\s.,!?;:()\-]", "", text)
    return text.strip()


def _extract_metadata(html: str, url: str) -> Dict[str, Any]:
    soup = BeautifulSoup(html, "html.parser")

    title = (soup.find("title") or type("", (), {"get_text": lambda *a, **k: ""})()).get_text(strip=True)
    desc_tag = soup.find("meta", attrs={"name": "description"})
    desc = desc_tag.get("content", "").strip() if desc_tag else ""
    kw_tag = soup.find("meta", attrs={"name": "keywords"})
    kw_raw = kw_tag.get("content", "").strip() if kw_tag else ""
    keywords = [k.strip() for k in kw_raw.split(",") if k.strip()]
    h1_tag = soup.find("h1")
    h1 = h1_tag.get_text(strip=True) if h1_tag else ""
    company_name = h1[:100] if h1 else title.split("|")[0].strip()[:100]

    return {
        "title": title,
        "description": desc,
        "keywords": keywords,
        "company_name": company_name,
    }


def _should_follow(url: str, anchor_text: str) -> bool:
    anchor = anchor_text.lower().strip()
    path = urlparse(url).path.lower()
    return any(kw in anchor or kw in path for kw in RELATED_PAGE_KEYWORDS)


def _is_same_domain(url: str, base_netloc: str) -> bool:
    netloc = urlparse(url).netloc.lower().replace("www.", "")
    return netloc == base_netloc.lower().replace("www.", "")


def _has_bad_extension(url: str) -> bool:
    path = urlparse(url).path.lower()
    return any(path.endswith(ext) for ext in DENY_EXTENSIONS)


def _normalize_url(url: str) -> str:
    """Strip fragment; remove trailing slash unless root path."""
    p = urlparse(url)
    normalized = f"{p.scheme}://{p.netloc}{p.path}"
    if p.query:
        normalized += f"?{p.query}"
    if normalized.endswith("/") and p.path != "/":
        normalized = normalized.rstrip("/")
    return normalized


# ─────────────────────────────────────────────
#  Core async crawl functions
# ─────────────────────────────────────────────
async def _scrape_page(page: Page, url: str) -> Optional[Dict[str, Any]]:
    """Navigate to a URL and extract content. Returns None on failure."""
    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=20_000)
        # Wait briefly for JS-rendered content to settle
        await page.wait_for_timeout(800)

        # Main document HTML
        html = await page.content()
        metadata = _extract_metadata(html, url)

        # Extract text from the main document
        text_chunks: list[str] = []
        main_text = _html_to_text(html)
        if main_text:
            text_chunks.append(main_text)

        # Also extract text from iframes/embedded frames (e.g. chat widgets),
        # which often contain important copy such as CTAs or qualification text.
        for frame in page.frames:
            # Skip the main frame; we've already processed it
            if frame == page.main_frame:
                continue
            try:
                frame_html = await frame.content()
            except Exception:
                # Cross-origin or inaccessible frame – skip silently
                continue
            frame_text = _html_to_text(frame_html or "")
            if frame_text:
                text_chunks.append(frame_text)

        content = "\n\n".join(text_chunks)

        if len(content) > MAX_CONTENT_LENGTH:
            content = content[:MAX_CONTENT_LENGTH] + "..."

        final_url = page.url  # May differ from `url` after redirects

        print(f"[Playwright] ✓ Scraped: {final_url} ({len(content.split())} words)")
        return {
            "url": final_url,
            "title": metadata["title"],
            "content": content,
            "metadata": metadata,
            "word_count": len(content.split()),
        }
    except Exception as e:
        print(f"[Playwright] ✗ Failed to scrape {url}: {e}")
        return None


async def _crawl_with_depth(
    browser: Browser,
    start_url: str,
    max_depth: int,
) -> List[Dict[str, Any]]:
    """Crawl start_url and follow related links up to max_depth."""
    parsed_base = urlparse(start_url)
    base_netloc = parsed_base.netloc

    visited: set[str] = set()
    results: List[Dict[str, Any]] = []
    queue: List[tuple[str, int]] = [(_normalize_url(start_url), 0)]

    context: BrowserContext = await browser.new_context(
        user_agent=USER_AGENT,
        ignore_https_errors=True,
    )

    try:
        page = await context.new_page()

        while queue and len(results) < MAX_PAGES:
            url, depth = queue.pop(0)
            if url in visited:
                continue
            visited.add(url)

            page_data = await _scrape_page(page, url)
            if not page_data:
                continue
            results.append(page_data)

            # Follow related links if within depth
            if depth < max_depth and len(results) < MAX_PAGES:
                html = await page.content()
                soup = BeautifulSoup(html, "html.parser")
                for a in soup.find_all("a", href=True):
                    href = a.get("href", "").strip()
                    if not href or href.startswith(("#", "javascript:", "mailto:", "tel:")):
                        continue
                    full_url = urljoin(url, href)
                    norm = _normalize_url(full_url)
                    if (
                        norm not in visited
                        and _is_same_domain(full_url, base_netloc)
                        and not _has_bad_extension(full_url)
                        and _should_follow(full_url, a.get_text())
                    ):
                        queue.append((norm, depth + 1))
    finally:
        await context.close()

    return results


async def _crawl_selected_urls(
    browser: Browser,
    selected_urls: List[str],
) -> List[Dict[str, Any]]:
    """Scrape an explicit list of URLs — no link following."""
    results: List[Dict[str, Any]] = []

    context: BrowserContext = await browser.new_context(
        user_agent=USER_AGENT,
        ignore_https_errors=True,
    )

    try:
        page = await context.new_page()
        # Don't limit when selected_urls are provided - crawl all of them
        print(f"[_crawl_selected_urls] Crawling {len(selected_urls)} selected URLs (no MAX_PAGES limit)")
        for i, url in enumerate(selected_urls, 1):
            print(f"[_crawl_selected_urls] Scraping {i}/{len(selected_urls)}: {url}")
            page_data = await _scrape_page(page, url)
            if page_data:
                results.append(page_data)
                print(f"[_crawl_selected_urls] ✓ Scraped: {url} ({page_data.get('word_count', 0)} words)")
            else:
                print(f"[_crawl_selected_urls] ✗ Failed to scrape: {url}")
    finally:
        await context.close()

    print(f"[_crawl_selected_urls] Completed: {len(results)}/{len(selected_urls)} URLs scraped")
    return results


async def _run_playwright_crawl(
    start_url: str,
    max_depth: int,
    selected_urls: Optional[List[str]],
) -> List[Dict[str, Any]]:
    """Top-level async entry point: launches browser, runs crawl, closes browser."""
    async with async_playwright() as pw:
        browser: Browser = await pw.chromium.launch(
            headless=True,
            args=[
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--disable-gpu",
                "--disable-extensions",
            ],
        )
        try:
            if selected_urls:
                return await _crawl_selected_urls(browser, selected_urls)
            else:
                return await _crawl_with_depth(browser, start_url, max_depth)
        finally:
            await browser.close()


# ─────────────────────────────────────────────
#  Sync bridge (thread-safe — works inside or
#  outside an existing event loop)
# ─────────────────────────────────────────────
def _run_sync(
    start_url: str,
    max_depth: int,
    selected_urls: Optional[List[str]],
) -> List[Dict[str, Any]]:
    """
    Run the Playwright crawl synchronously.

    If called from a thread that already has a running asyncio event loop
    (e.g. inside a FastAPI route via run_in_executor), we spin up a *new*
    loop in a fresh thread to avoid nest_asyncio complications.
    """
    result_holder: List[List[Dict[str, Any]]] = []
    exception_holder: List[Exception] = []

    def _thread_main():
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            pages = loop.run_until_complete(
                _run_playwright_crawl(start_url, max_depth, selected_urls)
            )
            result_holder.append(pages)
        except Exception as exc:
            exception_holder.append(exc)
        finally:
            loop.close()

    t = threading.Thread(target=_thread_main, daemon=True)
    t.start()
    t.join(timeout=120)

    if exception_holder:
        raise exception_holder[0]
    return result_holder[0] if result_holder else []


# ─────────────────────────────────────────────
#  Sitemap / link discovery (unchanged — uses httpx)
# ─────────────────────────────────────────────
def _fetch_sitemap_links(domain: str, max_links: int = 100) -> List[Dict[str, Any]]:
    sitemap_candidates = [
        f"{domain}/sitemap.xml",
        f"{domain}/sitemap_index.xml",
        f"{domain}/sitemaps.xml",
        f"{domain}/sitemap.txt",
    ]
    links: List[Dict[str, Any]] = []
    ns = "http://www.sitemaps.org/schemas/sitemap/0.9"

    try:
        with httpx.Client(timeout=10.0, follow_redirects=True) as client:
            for sitemap_url in sitemap_candidates:
                try:
                    r = client.get(sitemap_url, headers={"User-Agent": "Mozilla/5.0"})
                    if r.status_code != 200:
                        continue

                    if sitemap_url.endswith(".txt"):
                        for line in r.text.splitlines():
                            line = line.strip()
                            if line.startswith("http"):
                                links.append({"url": line, "title": None, "description": None})
                        if links:
                            break
                        continue

                    root = ET.fromstring(r.content)
                    tag = root.tag.lower()

                    if "sitemapindex" in tag:
                        for sm in root.findall(f"{{{ns}}}sitemap"):
                            loc = sm.find(f"{{{ns}}}loc")
                            if loc is None or not loc.text:
                                continue
                            try:
                                sub = client.get(loc.text.strip(), timeout=10.0)
                                if sub.status_code == 200:
                                    sub_root = ET.fromstring(sub.content)
                                    for u in sub_root.findall(f".//{{{ns}}}url"):
                                        l = u.find(f"{{{ns}}}loc")
                                        if l is not None and l.text:
                                            links.append({"url": l.text.strip(), "title": None, "description": None})
                                            if len(links) >= max_links:
                                                return links
                            except Exception:
                                continue
                    else:
                        for u in root.findall(f".//{{{ns}}}url"):
                            l = u.find(f"{{{ns}}}loc")
                            if l is not None and l.text:
                                links.append({"url": l.text.strip(), "title": None, "description": None})
                                if len(links) >= max_links:
                                    return links

                    if links:
                        break
                except Exception as e:
                    print(f"[CrawlerService] Sitemap error ({sitemap_url}): {e}")
    except Exception as e:
        print(f"[CrawlerService] Sitemap discovery error: {e}")

    return links[:max_links]


def _fetch_page_links(url: str, max_links: int = 100) -> List[Dict[str, Any]]:
    links: List[Dict[str, Any]] = []
    try:
        with httpx.Client(timeout=10.0, follow_redirects=True) as client:
            r = client.get(url, headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code == 200:
                soup = BeautifulSoup(r.text, "html.parser")
                parsed_base = urlparse(url)
                base_domain = f"{parsed_base.scheme}://{parsed_base.netloc}"
                base_netloc = parsed_base.netloc.lower().replace("www.", "")
                seen: set[str] = set()

                for a in soup.find_all("a", href=True):
                    href = a.get("href", "").strip()
                    if not href or href.startswith(("#", "javascript:", "mailto:", "tel:")):
                        continue
                    full_url = urljoin(base_domain, href)
                    parsed = urlparse(full_url)
                    if parsed.netloc.lower().replace("www.", "") != base_netloc:
                        continue
                    norm = _normalize_url(full_url)
                    if norm in seen:
                        continue
                    seen.add(norm)
                    title = a.get_text(strip=True) or a.get("title", "").strip() or None
                    links.append({
                        "url": full_url,
                        "title": title[:100] if title else None,
                        "description": None,
                    })
                    if len(links) >= max_links:
                        break
    except Exception as e:
        print(f"[CrawlerService] Page link discovery error: {e}")
    return links[:max_links]


# ─────────────────────────────────────────────
#  Public CrawlerService
# ─────────────────────────────────────────────
class CrawlerService:
    """
    Crawl company websites using Playwright (headless Chromium).
    Drop-in replacement — same return schema, same singleton pattern.

    Advantages over the Scrapy version:
    • No Twisted reactor conflicts with uvicorn/FastAPI
    • Renders JavaScript, SPAs, and dynamic content correctly
    • Handles redirects, cookies, and modern anti-bot measures better
    """

    # ── link discovery ────────────────────────

    def discover_links(
        self,
        url: str,
        use_sitemap: bool = True,
        max_links: int = 10000,
    ) -> Dict[str, Any]:
        if not url.startswith(("http://", "https://")):
            url = f"https://{url}"
        parsed = urlparse(url)
        domain = f"{parsed.scheme}://{parsed.netloc}"
        links: List[Dict[str, Any]] = []
        source = "page_links"

        print(f"[CrawlerService] Discovering links from: {url}")

        if use_sitemap:
            links = _fetch_sitemap_links(domain, max_links)
            if links:
                source = "sitemap"
                print(f"[CrawlerService] Found {len(links)} links from sitemap")

        if not links:
            links = _fetch_page_links(url, max_links)
            source = "page_links"
            print(f"[CrawlerService] Found {len(links)} links from page")

        return {
            "domain": domain,
            "links": links,
            "total_found": len(links),
            "source": source,
        }

    # ── main crawl ────────────────────────────

    def crawl_url(
        self,
        url: str,
        max_depth: int = 1,
        selected_urls: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        if not url.startswith(("http://", "https://")):
            url = f"https://{url}"

        mode = f"selected ({len(selected_urls)} URLs)" if selected_urls else f"depth={max_depth}"
        print(f"[CrawlerService] Starting Playwright crawl: {url}  [{mode}]")

        try:
            pages = _run_sync(url, max_depth, selected_urls)

            if not pages:
                return self._failure_result(url, "No pages scraped")

            combined = "\n\n".join(p["content"] for p in pages)
            first_meta = pages[0]["metadata"]
            company_name = first_meta.get("company_name") or self._company_from_url(url)

            result = {
                "company_url": url,
                "company_name": company_name,
                "title": first_meta.get("title", ""),
                "content": combined,
                "content_type": "website",
                "page_count": len(pages),
                "word_count": len(combined.split()),
                "crawled_at": datetime.utcnow().isoformat(),
                "crawl_status": "completed",
                "pages": pages,
            }
            print(f"[CrawlerService] Done: {len(pages)} pages, {len(combined)} chars")
            return result

        except Exception as e:
            print(f"[CrawlerService] Error: {e}")
            return self._failure_result(url, str(e))

    # ── helpers ───────────────────────────────

    @staticmethod
    def _company_from_url(url: str) -> str:
        domain = urlparse(url).netloc.replace("www.", "").split(".")[0]
        return domain.capitalize()

    @classmethod
    def _failure_result(cls, url: str, error: str) -> Dict[str, Any]:
        return {
            "company_url": url,
            "company_name": cls._company_from_url(url),
            "title": "",
            "content": "",
            "content_type": "website",
            "page_count": 0,
            "word_count": 0,
            "crawled_at": datetime.utcnow().isoformat(),
            "crawl_status": "failed",
            "error_message": error,
            "pages": [],
        }


# Global singleton — drop-in replacement
crawler_service = CrawlerService()