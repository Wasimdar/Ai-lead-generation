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
        """Verify HubSpot API key by making a test API call."""
        try:
            # HubSpot uses hapikey parameter for private app tokens
            # Test by fetching account info
            url = "https://api.hubapi.com/crm/v3/objects/contacts"
            headers = {
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            }
            
            # Try to get a single contact to verify the key
            response = requests.get(
                url,
                headers=headers,
                params={"limit": 1},
                timeout=10
            )
            
            if response.status_code == 200:
                return {
                    "valid": True,
                    "message": "HubSpot API key verified successfully"
                }
            elif response.status_code == 401:
                return {
                    "valid": False,
                    "message": "Invalid HubSpot API key"
                }
            else:
                # Even if we can't fetch contacts, 401 means invalid, other errors might be valid key
                # Try alternative: check account info endpoint
                account_url = "https://api.hubapi.com/account-info/v3/details"
                account_response = requests.get(
                    account_url,
                    headers=headers,
                    timeout=10
                )
                
                if account_response.status_code == 200:
                    return {
                        "valid": True,
                        "message": "HubSpot API key verified successfully"
                    }
                else:
                    return {
                        "valid": False,
                        "message": f"HubSpot API key verification failed: {response.status_code}"
                    }
        except requests.exceptions.RequestException as e:
            raise HTTPException(
                status_code=500,
                detail=f"Error verifying HubSpot API key: {str(e)}"
            )
    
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
