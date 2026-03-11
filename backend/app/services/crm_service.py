"""
CRM integration abstraction.

By default, this only logs payloads (safe). You can later plug in real
providers (HubSpot, Salesforce, etc.) by implementing CRMClient.
"""

from __future__ import annotations

from typing import Protocol, Dict, Any

from app.config import settings
import requests


class CRMClient(Protocol):
    def upsert_contact(self, data: Dict[str, Any]) -> None: ...


class LogCRMClient:
    def upsert_contact(self, data: Dict[str, Any]) -> None:
        print(f"[CRM] LOG upsert: {data}")


class HubSpotCRMClient:
    """Example real CRM client using HubSpot contacts API."""

    def __init__(self) -> None:
        self.api_key = settings.hubspot_api_key
        self.base_url = "https://api.hubapi.com/crm/v3/objects/contacts"

    def upsert_contact(self, data: Dict[str, Any]) -> None:
        if not self.api_key:
            print("[CRM] HubSpot API key missing; falling back to log")
            LogCRMClient().upsert_contact(data)
            return

        # Very minimal example mapping
        payload = {
            "properties": {
                "email": data.get("contact_email"),
                "firstname": data.get("contact_name"),
                "company": data.get("company_name"),
                "industry": data.get("industry"),
                "lifecyclestage": "lead",
                "hs_lead_status": data.get("qualification_tag"),
            }
        }
        try:
            resp = requests.post(
                self.base_url,
                json=payload,
                params={"hapikey": self.api_key},
                timeout=8,
            )
            print(f"[CRM] HubSpot upsert status={resp.status_code}")
        except Exception as e:
            print(f"[CRM] HubSpot upsert failed: {e}")


def get_crm_client() -> CRMClient:
    mode = (getattr(settings, "crm_mode", "") or "").lower()
    if mode == "hubspot":
        return HubSpotCRMClient()
    return LogCRMClient()

