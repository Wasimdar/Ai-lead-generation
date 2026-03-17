"""
CRM API key verification service.
Verifies API keys for different CRM platforms.
"""

import requests
from typing import Dict, Any, Optional
from fastapi import HTTPException


class CRMVerificationService:
    """Service to verify CRM API keys."""
    
    @staticmethod
    def verify_hubspot(api_key: str) -> Dict[str, Any]:
        """Verify HubSpot API key. Supports Private App tokens (recommended) and Personal Access Keys."""
        api_key = (api_key or "").strip()
        if not api_key:
            return {"valid": False, "message": "API key is required"}

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

        # 1) Try token info endpoint (works for Private App tokens)
        try:
            token_resp = requests.post(
                "https://api.hubapi.com/oauth/v2/private-apps/get/access-token-info",
                json={"tokenKey": api_key},
                headers={"Content-Type": "application/json"},
                timeout=10,
            )
            if token_resp.status_code == 200:
                return {"valid": True, "message": "HubSpot API key verified successfully"}
        except requests.exceptions.RequestException:
            pass

        # 2) Try CRM contacts endpoint (works for both Private App and Personal Access Keys with crm.objects.contacts.read)
        try:
            resp = requests.get(
                "https://api.hubapi.com/crm/v3/objects/contacts",
                headers=headers,
                params={"limit": 1},
                timeout=10,
            )
            if resp.status_code == 200:
                return {"valid": True, "message": "HubSpot API key verified successfully"}
            if resp.status_code == 401:
                return {
                    "valid": False,
                    "message": (
                        "Invalid HubSpot API key. Use an access token from a Legacy Private App: "
                        "Settings → Legacy Apps → Create Private App. Add scopes: crm.objects.contacts.read, "
                        "crm.objects.contacts.write. Personal Access Keys may not work for CRM."
                    ),
                }
            if resp.status_code == 403:
                return {
                    "valid": False,
                    "message": (
                        "HubSpot key lacks CRM permissions. Add crm.objects.contacts.read and "
                        "crm.objects.contacts.write to your Private App scopes."
                    ),
                }
        except requests.exceptions.RequestException:
            pass

        # 3) Try account info endpoint (broader scope, some keys may have this)
        try:
            acc_resp = requests.get(
                "https://api.hubapi.com/account-info/v3/details",
                headers=headers,
                timeout=10,
            )
            if acc_resp.status_code == 200:
                return {"valid": True, "message": "HubSpot API key verified successfully"}
        except requests.exceptions.RequestException:
            pass

        return {
            "valid": False,
            "message": (
                "Invalid HubSpot API key. Use an access token from a Legacy Private App: "
                "Settings → Legacy Apps → Create Private App. Add scopes: crm.objects.contacts.read, "
                "crm.objects.contacts.write."
            ),
        }
    
    @staticmethod
    def verify_salesforce(api_key: str, instance_url: Optional[str] = None) -> Dict[str, Any]:
        """Verify Salesforce API key (requires instance URL and access token)."""
        # Salesforce uses OAuth, so we'd need instance_url and access_token
        # For now, return a placeholder
        return {
            "valid": False,
            "message": "Salesforce integration requires OAuth setup"
        }
    
    @staticmethod
    def verify_pipedrive(api_key: str) -> Dict[str, Any]:
        """Verify Pipedrive API key."""
        try:
            # Pipedrive uses API token in URL parameter
            url = "https://api.pipedrive.com/v1/users/me"
            response = requests.get(
                url,
                params={"api_token": api_key},
                timeout=10
            )
            
            if response.status_code == 200:
                return {
                    "valid": True,
                    "message": "Pipedrive API key verified successfully"
                }
            elif response.status_code == 401:
                return {
                    "valid": False,
                    "message": "Invalid Pipedrive API key"
                }
            else:
                return {
                    "valid": False,
                    "message": f"Pipedrive API key verification failed: {response.status_code}"
                }
        except requests.exceptions.RequestException as e:
            raise HTTPException(
                status_code=500,
                detail=f"Error verifying Pipedrive API key: {str(e)}"
            )
    
    @staticmethod
    def verify_crm(crm_type: str, api_key: str) -> Dict[str, Any]:
        """Verify API key for the specified CRM type."""
        if not crm_type or not api_key:
            raise HTTPException(
                status_code=400,
                detail="CRM type and API key are required"
            )
        
        crm_type_lower = crm_type.lower()
        
        if crm_type_lower == "hubspot":
            return CRMVerificationService.verify_hubspot(api_key)
        elif crm_type_lower == "pipedrive":
            return CRMVerificationService.verify_pipedrive(api_key)
        elif crm_type_lower == "salesforce":
            return CRMVerificationService.verify_salesforce(api_key)
        else:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported CRM type: {crm_type}. Supported types: hubspot, pipedrive, salesforce"
            )


crm_verification_service = CRMVerificationService()
