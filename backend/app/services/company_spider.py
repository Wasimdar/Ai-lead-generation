import random
from scrapy.crawler import CrawlerRunner
from typing import List, Dict
from twisted.internet import asyncioreactor
import asyncio
import sys
import subprocess
import json

import scrapy

# Ensure Twisted uses the running asyncio event loop
try:
    asyncioreactor.install()
except Exception:
    pass

# --- Scrapy Spider for Multiple Platforms ---
class CompanySpider(scrapy.Spider):
    name = "company_spider"
    BAD_PROXIES = set()


    USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 13_0) AppleWebKit/537.36 Chrome/119.0.0.0 Safari/537.36",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/118.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:120.0) Gecko/20100101 Firefox/120.0"
    ]

    PROXIES = [
        "http://macimryo:z8qwf3tkn6sm@31.59.20.176:6754",
        "http://macimryo:z8qwf3tkn6sm@23.95.150.145:6114",
        "http://macimryo:z8qwf3tkn6sm@198.23.239.134:6540",
        "http://macimryo:z8qwf3tkn6sm@45.38.107.97:6014",
        "http://macimryo:z8qwf3tkn6sm@107.172.163.27:6543",
        "http://macimryo:z8qwf3tkn6sm@198.105.121.200:6462",
        "http://macimryo:z8qwf3tkn6sm@216.10.27.159:6837",
        "http://macimryo:z8qwf3tkn6sm@142.111.67.146:5611",
        "http://macimryo:z8qwf3tkn6sm@191.96.254.138:6185",
        "http://macimryo:z8qwf3tkn6sm@31.58.9.4:6077"
    ]

    custom_settings = {
        "DOWNLOAD_DELAY": 2,
        "CONCURRENT_REQUESTS": 1,
        "LOG_LEVEL": "ERROR",
        "RETRY_ENABLED": True,
        "RETRY_TIMES": 3,
        "HTTPERROR_ALLOWED_CODES": [403],
    }

    def __init__(self, platform: str = "yellowpages", query: str = "healthcare", location: str = "United States", *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.platform = platform
        self.query = query
        self.location = location
        self.results = []

    def start_requests(self):
        url = self.get_platform_url()
        self.logger.debug(f"Generated URL: {url}")
        yield scrapy.Request(
            url=url,
            callback=self.parse,
            headers=self.get_headers(),
            meta={"proxy": self.get_proxy()}
        )

    def get_platform_url(self):
        if self.platform == "yellowpages":
            return f"https://www.yellowpages.com/search?search_terms={self.query}&geo_location_terms={self.location.replace(' ', '+')}"
        elif self.platform == "bing":
            return f"https://www.bing.com/search?q=site%3Alinkedin.com%2Fcompany+\"{self.query}\"+\"{self.location}\""
        # Add more platforms as needed
        return f"https://www.yellowpages.com/search?search_terms={self.query}&geo_location_terms={self.location.replace(' ', '+')}"

    def get_headers(self):
        """Return default headers for requests."""
        return {
            "User-Agent": random.choice(self.USER_AGENTS),
            "Accept-Language": "en-US,en;q=0.9",
        }

    def get_proxy(self):
        """Return a working proxy or None if no proxies are available."""
        working_proxies = [p for p in self.PROXIES if p not in self.BAD_PROXIES]
        if not working_proxies:
            return None
        return random.choice(working_proxies)

    def parse(self, response):
        if response.status == 403:
            self.logger.warning(f"403 Forbidden response received for URL: {response.url}. Retrying with a new proxy and User-Agent.")
            yield scrapy.Request(
                url=response.url,
                callback=self.parse,
                headers=self.get_headers(),
                meta={"proxy": self.get_proxy()},
                dont_filter=True
            )
        else:
            self.logger.debug(f"Parsing response from {response.url}")
            # Add your parsing logic here
            pass

    # ...existing code...

# --- Async runner for FastAPI integration ---
async def run_company_spider(platform: str, query: str, location: str) -> list:
    result = subprocess.run(
        [
            sys.executable,
            'app/services/company_spider_script.py',
            platform,
            query,
            location
        ],
        capture_output=True,
        text=True
    )
    if result.returncode != 0:
        print("Spider subprocess failed:", result.stderr)
        raise RuntimeError(f"Spider subprocess failed: {result.stderr}")
    if not result.stdout.strip():
        print("Spider subprocess returned no output")
        return []
    try:
        return json.loads(result.stdout)
    except Exception as e:
        print("Spider subprocess output was not valid JSON:", result.stdout)
        raise RuntimeError("Spider subprocess output was not valid JSON") from e