"""
Centralized Pydantic schemas for outreach, company-fit, and legacy discovery.
All schema imports should use: from app.schemas import ...
"""
from pydantic import BaseModel, field_validator
from typing import List, Optional


# Legacy schemas (used by deprecated services; kept for compatibility)
class LeadSearchRequest(BaseModel):
    industries: List[str]
    geography: Optional[str] = None
    company_size: Optional[str] = None
    services: Optional[List[str]] = None


class Company(BaseModel):
    """Legacy company shape for discovery pipeline."""
    name: str
    industry: str
    size: str
    signals: List[str]
    priority: str  # High, Medium, Exploratory
    decision_makers: List[str]
    contacts: List[str]
    summary: str


class OutreachRequest(BaseModel):
    company_name: str
    contact_name: str
    industry: str
    tone: str  # Professional, Consultative, Conversational
    length: str  # Summary, Comprehensive, Detailed
    email_type: str = "Standard Business"  # Quick Touch, Standard Business, Consultative
    cta_style: str  # Meeting request, Demo invite, Value discussion
    company_context: Optional[str] = None
    outreach_angle: Optional[str] = None
    decision_maker_roles: Optional[List[str]] = None
    company_size: Optional[str] = None
    buying_signal_count: Optional[int] = None
    engagement_level: Optional[str] = "Unknown"  # None, Low, Medium, High, Unknown


class EmailDraft(BaseModel):
    subject: str
    body: str
    mql_score: int
    qualification_tag: Optional[str] = None


class OutreachActionRequest(BaseModel):
    company_name: str
    contact_name: str
    subject: str
    body: str
    lead_id: Optional[int] = None
    contact_email: Optional[str] = None
    scheduled_at: Optional[str] = None


class OutreachActionResponse(BaseModel):
    status: str
    message: str


class ReplySentimentRequest(BaseModel):
    reply_text: str


class ReplySentimentResponse(BaseModel):
    sentiment: str  # Positive, Neutral, Negative
    confidence: int  # 0-100
    rationale: str


class CRMExportRequest(BaseModel):
    company_name: str
    contact_name: str
    contact_email: Optional[str] = None
    industry: str
    mql_score: int
    qualification_tag: str
    outreach_angle: Optional[str] = None
    geography: Optional[str] = None  # Country/region from lead
    phone: Optional[str] = None
    website: Optional[str] = None
    city: Optional[str] = None

    @field_validator("mql_score", mode="before")
    @classmethod
    def coerce_mql_score(cls, v):
        """Accept float from frontend (e.g. 78.57) and round to int."""
        if isinstance(v, (int, float)):
            return int(round(v))
        return v


class CRMExportResponse(BaseModel):
    status: str  # 'exported' | 'saved_locally' | 'error'
    message: str
    exported_fields: List[str]
    crm_connected: bool = False
    crm_platform: Optional[str] = None  # e.g. 'hubspot', 'pipedrive'


class CompanyFitRequest(BaseModel):
    """Request to analyze how our company can help a specific lead."""

    lead_company_name: str
    lead_industry: str
    lead_description: str
    lead_outreach_angle: Optional[str] = None


class CompanyFitResponse(BaseModel):
    """AI-generated analysis of company-fit and pitch outline."""

    fit_summary: str
    alignment_points: List[str]
    suggested_use_cases: List[str]
    email_opening: str
    email_body_outline: str


class DecisionMakerAnalysisRequest(BaseModel):
    """Request for role-level decision-maker identification (separate from business fit)."""

    lead_company_name: str
    lead_industry: str
    lead_description: str
    lead_outreach_angle: Optional[str] = None
    company_size: Optional[str] = None
    geography: Optional[str] = None
    known_decision_makers: Optional[List[str]] = None


class DecisionMakerAnalysisResponse(BaseModel):
    """
    Role-level decision-maker guidance.

    This is intentionally separate from business-fit so teams can see:
    - Which senior roles to approach
    - Why each role is relevant for this opportunity
    - Any assumptions or caveats
    """

    recommended_roles: List[str]
    role_explanations: List[str]
    overall_summary: str
