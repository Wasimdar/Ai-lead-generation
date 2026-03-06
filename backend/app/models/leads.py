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
    lead_id = Column(Integer, ForeignKey("leads.id"))
    subject = Column(String)
    body = Column(Text)
    sent_at = Column(DateTime)
    status = Column(String, default="draft")  # draft, sent, opened, replied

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
    signals_json = Column(Text)  # JSON string
    decision_makers_json = Column(Text)  # JSON string
    suggested_use_cases_json = Column(Text)  # JSON string
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    company = relationship("Company", back_populates="intelligence")