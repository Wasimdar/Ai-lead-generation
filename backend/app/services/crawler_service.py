"""
Web crawler service for scraping company websites and extracting content.
"""
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from typing import List, Dict, Any, Optional
import re
from datetime import datetime


class CrawlerService:
    """Service for crawling and extracting content from company websites."""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        self.max_pages = 5  # Limit pages per crawl
        self.max_content_length = 50000  # Max characters per page
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize extracted text."""
        if not text:
            return ""
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        # Remove special characters but keep basic punctuation
        text = re.sub(r'[^\w\s\.\,\!\?\;\:\-\(\)]', '', text)
        return text.strip()
    
    def _extract_text_from_html(self, html: str) -> str:
        """Extract readable text from HTML."""
        soup = BeautifulSoup(html, 'html.parser')
        
        # Remove script and style elements
        for script in soup(["script", "style", "nav", "footer", "header"]):
            script.decompose()
        
        # Get text
        text = soup.get_text()
        return self._clean_text(text)
    
    def _extract_metadata(self, soup: BeautifulSoup, url: str) -> Dict[str, Any]:
        """Extract metadata from HTML."""
        metadata = {
            "title": "",
            "description": "",
            "keywords": [],
            "company_name": "",
        }
        
        # Title
        title_tag = soup.find('title')
        if title_tag:
            metadata["title"] = title_tag.get_text().strip()
        
        # Meta description
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        if meta_desc:
            metadata["description"] = meta_desc.get('content', '').strip()
        
        # Meta keywords
        meta_keywords = soup.find('meta', attrs={'name': 'keywords'})
        if meta_keywords:
            keywords = meta_keywords.get('content', '').strip()
            metadata["keywords"] = [k.strip() for k in keywords.split(',') if k.strip()]
        
        # Try to extract company name from title or h1
        h1 = soup.find('h1')
        if h1:
            metadata["company_name"] = h1.get_text().strip()[:100]
        elif metadata["title"]:
            # Extract from title (often "Company Name | Tagline")
            parts = metadata["title"].split('|')
            metadata["company_name"] = parts[0].strip()[:100]
        
        return metadata
    
    def crawl_url(self, url: str, max_depth: int = 1) -> Dict[str, Any]:
        """
        Crawl a company URL and extract content.
        Returns structured data with content, metadata, and embeddings-ready text.
        """
        if not url.startswith(('http://', 'https://')):
            url = f'https://{url}'
        
        parsed = urlparse(url)
        base_url = f"{parsed.scheme}://{parsed.netloc}"
        
        print(f"[CrawlerService] Starting crawl: {url}")
        
        crawled_pages: List[Dict[str, Any]] = []
        visited_urls = set()
        
        try:
            # Start with main page
            response = self.session.get(url, timeout=10, allow_redirects=True)
            response.raise_for_status()
            
            final_url = response.url
            visited_urls.add(final_url)
            
            html = response.text
            soup = BeautifulSoup(html, 'html.parser')
            
            # Extract metadata
            metadata = self._extract_metadata(soup, final_url)
            
            # Extract main content
            content = self._extract_text_from_html(html)
            
            # Limit content length
            if len(content) > self.max_content_length:
                content = content[:self.max_content_length] + "..."
            
            crawled_pages.append({
                "url": final_url,
                "title": metadata["title"],
                "content": content,
                "metadata": metadata,
                "word_count": len(content.split()),
            })
            
            # If depth > 0, crawl related pages (About, Services, etc.)
            if max_depth > 0:
                related_links = self._find_related_links(soup, base_url, visited_urls)
                for link_url in related_links[:self.max_pages - 1]:
                    try:
                        page_data = self._crawl_single_page(link_url)
                        if page_data:
                            crawled_pages.append(page_data)
                            visited_urls.add(link_url)
                    except Exception as e:
                        print(f"[CrawlerService] Failed to crawl {link_url}: {e}")
                        continue
            
            # Combine all pages
            combined_content = "\n\n".join([p["content"] for p in crawled_pages])
            combined_title = metadata["title"] or crawled_pages[0]["title"]
            company_name = metadata["company_name"] or self._extract_company_name_from_url(url)
            
            result = {
                "company_url": url,
                "company_name": company_name,
                "title": combined_title,
                "content": combined_content,
                "content_type": "website",
                "page_count": len(crawled_pages),
                "word_count": len(combined_content.split()),
                "crawled_at": datetime.utcnow().isoformat(),
                "crawl_status": "completed",
                "pages": crawled_pages,
            }
            
            print(f"[CrawlerService] Crawl completed: {len(crawled_pages)} pages, {len(combined_content)} chars")
            return result
            
        except requests.exceptions.RequestException as e:
            print(f"[CrawlerService] Crawl failed: {e}")
            return {
                "company_url": url,
                "company_name": self._extract_company_name_from_url(url),
                "title": "",
                "content": "",
                "content_type": "website",
                "page_count": 0,
                "word_count": 0,
                "crawled_at": datetime.utcnow().isoformat(),
                "crawl_status": "failed",
                "error_message": str(e),
                "pages": [],
            }
    
    def _crawl_single_page(self, url: str) -> Optional[Dict[str, Any]]:
        """Crawl a single page."""
        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'html.parser')
            metadata = self._extract_metadata(soup, url)
            content = self._extract_text_from_html(response.text)
            
            if len(content) > self.max_content_length:
                content = content[:self.max_content_length] + "..."
            
            return {
                "url": url,
                "title": metadata["title"],
                "content": content,
                "metadata": metadata,
                "word_count": len(content.split()),
            }
        except Exception as e:
            print(f"[CrawlerService] Single page crawl failed for {url}: {e}")
            return None
    
    def _find_related_links(self, soup: BeautifulSoup, base_url: str, visited: set) -> List[str]:
        """Find related links (About, Services, Products, etc.)."""
        related_keywords = ['about', 'company', 'services', 'products', 'solutions', 'what-we-do']
        links = []
        
        for a_tag in soup.find_all('a', href=True):
            href = a_tag.get('href', '')
            text = a_tag.get_text().lower().strip()
            
            # Check if link text contains related keywords
            if any(keyword in text for keyword in related_keywords):
                full_url = urljoin(base_url, href)
                parsed = urlparse(full_url)
                
                # Only same domain
                if parsed.netloc == urlparse(base_url).netloc:
                    if full_url not in visited and full_url not in links:
                        links.append(full_url)
        
        return links[:self.max_pages]
    
    def _extract_company_name_from_url(self, url: str) -> str:
        """Extract company name from URL."""
        parsed = urlparse(url)
        domain = parsed.netloc.replace('www.', '').split('.')[0]
        return domain.capitalize()


# Global singleton instance
crawler_service = CrawlerService()
