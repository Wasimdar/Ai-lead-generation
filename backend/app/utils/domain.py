"""
Domain and URL utilities shared across routers and agents.
"""
from urllib.parse import urlparse


def extract_domain(website: str) -> str:
    """
    Normalize a raw website/url into a clean domain name, e.g.:
      "https://www.example.com/about" -> "example.com"
      "example.com" -> "example.com"
    """
    if not website:
        return ""
    try:
        url = website.strip()
        if "://" not in url:
            url = f"https://{url}"
        parsed = urlparse(url)
        host = (parsed.netloc or parsed.path).lower().strip()
        if host.startswith("www."):
            host = host[4:]
        host = host.split("/", 1)[0]
        return host
    except Exception:
        return website.strip().lower()
