from sqlalchemy import Column, Integer, String, Boolean, DateTime
from datetime import datetime
from app.utils.database import Base

class UserSettings(Base):
    __tablename__ = "user_settings"

    id = Column(Integer, primary_key=True, index=True)
    
    # Ethical Data Usage
    only_verified_sources = Column(Boolean, default=True)
    show_confidence_indicators = Column(Boolean, default=True)
    respect_rate_limits = Column(Boolean, default=True)
    
    # Notifications
    notify_high_priority_leads = Column(Boolean, default=True)
    notify_email_replies = Column(Boolean, default=True)
    weekly_discovery_digest = Column(Boolean, default=False)
    
    # Integrations
    crm_type = Column(String, nullable=True)  # e.g., 'hubspot', 'salesforce', 'pipedrive'
    crm_api_key = Column(String, nullable=True)
    crm_connected = Column(Boolean, default=False)
    linkedin_api_key = Column(String, nullable=True)
    
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
