from sqlalchemy import Column, Integer, String, Text, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from app.utils.database import Base

class Company(Base):
    __tablename__ = "companies"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    industry = Column(String)
    geography = Column(String)
    size = Column(String)  # e.g., "1-10", "11-50", etc.
    website = Column(String)
    description = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    leads = relationship("Lead", back_populates="company")
    intelligence = relationship("CompanyIntelligence", back_populates="company", uselist=False)

class Lead(Base):
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"))
    name = Column(String)
    title = Column(String)
    email = Column(String, unique=True, index=True)
    linkedin_url = Column(String)
    email_pattern = Column(String)  # Pattern used to generate email (e.g., "first.last@domain")
    is_email_original = Column(String, default="true")  # "true" for original, "false" for pattern-generated
    mql_score = Column(Float, default=0.0)
    qualification_signals = Column(Text)  # JSON string
    status = Column(String, default="discovered")  # discovered, qualified, contacted
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    company = relationship("Company", back_populates="leads")
    outreach_emails = relationship("OutreachEmail", back_populates="lead")

class OutreachEmail(Base):
    __tablename__ = "outreach_emails"

    id = Column(Integer, primary_key=True, index=True)
    lead_id = Column(Integer, ForeignKey("leads.id"), nullable=True)
    company_name = Column(String, nullable=True)
    contact_email = Column(String, nullable=True)
    subject = Column(String)
    body = Column(Text)
    sent_at = Column(DateTime, nullable=True)
    scheduled_at = Column(DateTime, nullable=True)
    status = Column(String, default="draft")  # draft, scheduled, sent, opened, replied
    tracking_token = Column(String, unique=True, nullable=True, index=True)
    opened_at = Column(DateTime, nullable=True)
    click_count = Column(Integer, default=0)

    lead = relationship("Lead", back_populates="outreach_emails")


class CompanyIntelligence(Base):
    __tablename__ = "company_intelligence"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), unique=True, index=True)
    priority = Column(String, default="Medium")
    status = Column(String, default="New")
    mql_score = Column(Float, default=70.0)
    mql_tag = Column(String, default="Warm Lead")
    outreach_angle = Column(Text)
    industry_insight = Column(Text, nullable=True)   # AI-generated per-company insight
    pain_points_json = Column(Text, nullable=True)   # JSON list of top-3 pain points
    signals_json = Column(Text)  # JSON string
    decision_makers_json = Column(Text)  # JSON string
    suggested_use_cases_json = Column(Text)  # JSON string
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    company = relationship("Company", back_populates="intelligence")


class DiscoveryJob(Base):
    """
    Background discovery job used by Celery.

    Stores the original request, current status, and the serialized
    LeadIntelligence-style results so the frontend can poll safely.
    """

    __tablename__ = "discovery_jobs"

    id = Column(Integer, primary_key=True, index=True)
    status = Column(String, default="pending")  # pending, running, completed, failed
    request_json = Column(Text)  # Original LeadDiscoveryRequest as JSON string
    result_json = Column(Text, nullable=True)  # JSON list of leads in API shape
    error = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class LeadFeedback(Base):
    """
    Human-in-the-loop feedback events for discovered leads.
    Used to let AI learn from which leads were validated, edited, or rejected.
    """

    __tablename__ = "lead_feedback"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), index=True)
    event_type = Column(String)  # e.g. "validated", "rejected", "edited"
    context = Column(Text)  # free-form JSON/text snapshot of the lead at feedback time
    # Extended fields for weighted learning
    signal_types_json = Column(Text, nullable=True)   # JSON list of signal types present when validated
    priority = Column(String, nullable=True)           # priority at time of feedback
    mql_score = Column(Float, nullable=True)           # MQL score at time of feedback
    created_at = Column(DateTime, default=datetime.utcnow)