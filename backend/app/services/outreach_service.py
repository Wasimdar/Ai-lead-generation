"""
Outreach service - business logic for email generation, company context, and CRM export.
Extracted from routers for better separation of concerns.
"""
import re
import json
import csv
from io import StringIO
from typing import List, Tuple

from sqlalchemy.orm import Session

from app.models.company_data import CompanyData


def build_company_context_from_docs(docs: List[CompanyData], max_chars: int = 2500) -> str:
    """Build a rich context string from crawled company data."""
    if not docs:
        return ""
    snippets: List[str] = []
    for d in docs:
        source_label = d.company_name or d.company_url
        content = (d.content or "")[:max_chars]
        snippets.append(
            f"Source: {source_label}\n"
            f"Title: {d.title or ''}\n"
            f"Content snippet:\n{content}\n"
        )
    return "\n\n---\n\n".join(snippets)


def build_contact_block_from_docs(docs: List[CompanyData]) -> Tuple[str, str]:
    """
    Derive a contact signature block from our crawled company data.
    Returns (signature_block, company_name).
    """
    if not docs:
        return "", ""

    primary = docs[0]
    name = primary.company_name or "Our Team"
    website = primary.company_url or ""
    content = (primary.content or "")[:5000]

    email_match = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", content)
    phone_match = re.search(r"\+?\d[\d\s\-]{7,}\d", content)

    lines: List[str] = [name]
    if email_match:
        lines.append(f"Email: {email_match.group(0)}")
    if phone_match:
        lines.append(f"Phone: {phone_match.group(0).strip()}")
    if website:
        lines.append(f"Website: {website}")

    return "\n".join(lines), name


def build_crm_export_data(
    company_name: str,
    contact_name: str,
    contact_email: str | None,
    industry: str,
    mql_score: int,
    qualification_tag: str,
    outreach_angle: str | None,
    linkedin_url: str | None = None,
    contact_role: str | None = None,
    geography: str | None = None,
    phone: str | None = None,
    website: str | None = None,
    city: str | None = None,
) -> dict:
    """Build CRM-ready data structure for export. Uses dummy values when fields are empty."""
    import datetime
    # Use geography as country when available; dummy fallback so HubSpot fields are populated
    country = (geography or "").strip() or "AI Lead"
    city_val = (city or "").strip() or country
    phone_val = (phone or "").strip()
    website_val = (website or "").strip()
    return {
        "company_name": company_name,
        "contact_name": contact_name,
        "contact_email": (contact_email or "").strip() or None,
        "industry": industry,
        "mql_score": mql_score,
        "qualification_tag": qualification_tag,
        "outreach_angle": outreach_angle,
        "linkedin_url": linkedin_url,
        "contact_role": contact_role,
        "geography": geography,
        "country": country,
        "city": city_val,
        "phone": phone_val,
        "website": website_val,
        "exported_at": json.dumps({"timestamp": str(datetime.datetime.utcnow())}),
    }


def crm_data_to_csv(crm_data: dict) -> str:
    """Convert CRM data dict to CSV string."""
    csv_buffer = StringIO()
    writer = csv.DictWriter(csv_buffer, fieldnames=crm_data.keys())
    writer.writeheader()
    writer.writerow(crm_data)
    return csv_buffer.getvalue()
