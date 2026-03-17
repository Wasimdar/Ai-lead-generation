"""
CRM integration abstraction.

Uses user_settings (crm_type, crm_api_key, crm_connected) for connection.
When not connected, logs payloads locally. Supports HubSpot and Pipedrive.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, Dict, Any, Optional

import requests


@dataclass
class CRMUpsertResult:
    """Result of a CRM upsert operation."""
    success: bool
    platform: Optional[str] = None  # e.g. 'hubspot', 'pipedrive'
    error: Optional[str] = None
    is_connected: bool = False  # True if a real CRM was used


def _map_qualification_to_hubspot_lead_status(tag: Optional[str]) -> str:
    """Map our MQL tags to HubSpot hs_lead_status enum values."""
    if not tag:
        return "NEW"
    tag_lower = str(tag).strip().lower()
    mapping = {
        "cold lead": "NEW",
        "warm lead": "OPEN",
        "high-intent prospect": "IN PROGRESS",
    }
    return mapping.get(tag_lower, "NEW")


class CRMClient(Protocol):
    def upsert_contact(self, data: Dict[str, Any]) -> CRMUpsertResult: ...


class LogCRMClient:
    """Fallback client when no CRM is connected. Logs locally only."""

    def upsert_contact(self, data: Dict[str, Any]) -> CRMUpsertResult:
        print(f"[CRM] LOG upsert (not connected): {data}")
        return CRMUpsertResult(
            success=True,
            platform=None,
            error=None,
            is_connected=False,
        )


class HubSpotCRMClient:
    """HubSpot CRM client using contacts API."""

    def __init__(self, api_key: str) -> None:
        self.api_key = (api_key or "").strip()
        self.base_url = "https://api.hubapi.com/crm/v3/objects/contacts"

    def upsert_contact(self, data: Dict[str, Any]) -> CRMUpsertResult:
        if not self.api_key:
            print("[CRM] HubSpot API key missing")
            return CRMUpsertResult(
                success=False,
                platform="hubspot",
                error="HubSpot API key is not configured",
                is_connected=False,
            )

        contact_name = data.get("contact_name") or "Contact"
        parts = contact_name.strip().split(None, 1)
        firstname = parts[0] if parts else "Contact"
        lastname = (parts[1] or "").strip() if len(parts) > 1 else ""
        props = {
            "firstname": firstname,
            "company": data.get("company_name"),
            "industry": data.get("industry"),
            "lifecyclestage": "lead",
            "hs_lead_status": _map_qualification_to_hubspot_lead_status(data.get("qualification_tag")),
        }
        if lastname:
            props["lastname"] = lastname
        if data.get("contact_email"):
            props["email"] = data["contact_email"]
        if data.get("phone"):
            props["phone"] = data["phone"]
        if data.get("country"):
            props["country"] = data["country"]
        if data.get("city"):
            props["city"] = data["city"]
        if data.get("website"):
            props["website"] = data["website"]
        payload = {"properties": props}
        try:
            resp = requests.post(
                self.base_url,
                json=payload,
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=10,
            )
            if resp.status_code in (200, 201):
                print(f"[CRM] HubSpot upsert status={resp.status_code}")
                return CRMUpsertResult(
                    success=True,
                    platform="hubspot",
                    error=None,
                    is_connected=True,
                )
            try:
                err_body = resp.json()
                err_msg = err_body.get("message", err_body.get("error", resp.text))[:200]
            except Exception:
                err_msg = resp.text[:200] if resp.text else f"HTTP {resp.status_code}"
            return CRMUpsertResult(
                success=False,
                platform="hubspot",
                error=f"HubSpot API error: {err_msg}",
                is_connected=True,
            )
        except requests.exceptions.Timeout:
            return CRMUpsertResult(
                success=False,
                platform="hubspot",
                error="HubSpot API request timed out",
                is_connected=True,
            )
        except requests.exceptions.RequestException as e:
            return CRMUpsertResult(
                success=False,
                platform="hubspot",
                error=f"HubSpot connection failed: {str(e)}",
                is_connected=True,
            )


class PipedriveCRMClient:
    """Pipedrive CRM client."""

    def __init__(self, api_key: str) -> None:
        self.api_key = (api_key or "").strip()
        self.base_url = "https://api.pipedrive.com/v1"

    def upsert_contact(self, data: Dict[str, Any]) -> CRMUpsertResult:
        if not self.api_key:
            return CRMUpsertResult(
                success=False,
                platform="pipedrive",
                error="Pipedrive API key is not configured",
                is_connected=False,
            )

        # Pipedrive persons API
        payload = {
            "name": data.get("contact_name"),
            "email": [{"value": data.get("contact_email"), "primary": True}],
            "org_name": data.get("company_name"),
        }
        try:
            resp = requests.post(
                f"{self.base_url}/persons",
                json=payload,
                params={"api_token": self.api_key},
                timeout=10,
            )
            if resp.status_code in (200, 201):
                result = resp.json()
                if result.get("success"):
                    print(f"[CRM] Pipedrive upsert status={resp.status_code}")
                    return CRMUpsertResult(
                        success=True,
                        platform="pipedrive",
                        error=None,
                        is_connected=True,
                    )
                err_msg = result.get("error", "Unknown error")[:200]
                return CRMUpsertResult(
                    success=False,
                    platform="pipedrive",
                    error=f"Pipedrive API error: {err_msg}",
                    is_connected=True,
                )
            try:
                err_body = resp.json()
                err_msg = err_body.get("error", resp.text)[:200]
            except Exception:
                err_msg = resp.text[:200] if resp.text else f"HTTP {resp.status_code}"
            return CRMUpsertResult(
                success=False,
                platform="pipedrive",
                error=f"Pipedrive API error: {err_msg}",
                is_connected=True,
            )
        except requests.exceptions.Timeout:
            return CRMUpsertResult(
                success=False,
                platform="pipedrive",
                error="Pipedrive API request timed out",
                is_connected=True,
            )
        except requests.exceptions.RequestException as e:
            return CRMUpsertResult(
                success=False,
                platform="pipedrive",
                error=f"Pipedrive connection failed: {str(e)}",
                is_connected=True,
            )


def get_crm_client_from_settings(user_settings: Any) -> CRMClient:
    """
    Get CRM client from user_settings (UserSettings model).
    Returns LogCRMClient when crm_connected is False or crm_type is unsupported.
    """
    if not user_settings:
        return LogCRMClient()

    connected = getattr(user_settings, "crm_connected", False)
    crm_type = (getattr(user_settings, "crm_type", None) or "").strip().lower()
    api_key = (getattr(user_settings, "crm_api_key", None) or "").strip()

    if not connected or not crm_type or not api_key:
        return LogCRMClient()

    if crm_type == "hubspot":
        return HubSpotCRMClient(api_key=api_key)
    if crm_type == "pipedrive":
        return PipedriveCRMClient(api_key=api_key)
    if crm_type == "salesforce":
        # Salesforce requires OAuth; not implemented yet
        print(f"[CRM] Salesforce not yet implemented; falling back to log")
        return LogCRMClient()

    print(f"[CRM] Unsupported CRM type: {crm_type}; falling back to log")
    return LogCRMClient()
