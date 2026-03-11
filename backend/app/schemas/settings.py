from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class UserSettingsBase(BaseModel):
    only_verified_sources: bool = True
    show_confidence_indicators: bool = True
    respect_rate_limits: bool = True
    notify_high_priority_leads: bool = True
    notify_email_replies: bool = True
    weekly_discovery_digest: bool = False
    crm_type: Optional[str] = None
    crm_api_key: Optional[str] = None
    crm_connected: bool = False
    linkedin_api_key: Optional[str] = None

class UserSettingsUpdate(UserSettingsBase):
    pass

class UserSettings(UserSettingsBase):
    id: int
    updated_at: datetime

    class Config:
        from_attributes = True
