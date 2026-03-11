from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.utils.database import get_db
from app.schemas.settings import UserSettings, UserSettingsUpdate
from app.services.settings_service import settings_service
from app.services.crm_verification import crm_verification_service

router = APIRouter()


class CRMVerifyRequest(BaseModel):
    crm_type: str
    api_key: str


@router.get("", response_model=UserSettings)
def get_settings(db: Session = Depends(get_db)):
    """Fetch user settings."""
    return settings_service.get_settings(db)


@router.post("", response_model=UserSettings)
def update_settings(
    settings_update: UserSettingsUpdate, 
    db: Session = Depends(get_db)
):
    """Update user settings."""
    return settings_service.update_settings(db, settings_update)


@router.post("/crm/verify")
def verify_crm(
    request: CRMVerifyRequest,
    db: Session = Depends(get_db)
):
    """Verify CRM API key and connect if valid."""
    try:
        # Verify the API key
        verification_result = crm_verification_service.verify_crm(
            request.crm_type,
            request.api_key
        )
        
        if not verification_result["valid"]:
            raise HTTPException(
                status_code=400,
                detail=verification_result["message"]
            )
        
        # Update settings with CRM connection
        settings = settings_service.get_settings(db)
        settings.crm_type = request.crm_type
        settings.crm_api_key = request.api_key
        settings.crm_connected = True
        
        db.add(settings)
        db.commit()
        db.refresh(settings)
        
        return {
            "success": True,
            "message": verification_result["message"],
            "settings": settings
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error verifying CRM: {str(e)}"
        )


@router.post("/crm/disconnect")
def disconnect_crm(db: Session = Depends(get_db)):
    """Disconnect CRM integration."""
    try:
        settings = settings_service.get_settings(db)
        settings.crm_type = None
        settings.crm_api_key = None
        settings.crm_connected = False
        
        db.add(settings)
        db.commit()
        db.refresh(settings)
        
        return {
            "success": True,
            "message": "CRM disconnected successfully",
            "settings": settings
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error disconnecting CRM: {str(e)}"
        )
