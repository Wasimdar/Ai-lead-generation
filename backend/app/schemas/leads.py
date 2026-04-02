from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class CompanyBase(BaseModel):
    name: str
    industry: str
    geography: str
    size: str
    website: Optional[str] = None
    description: Optional[str] = None

class CompanyCreate(CompanyBase):
    pass

class Company(CompanyBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class LeadBase(BaseModel):
    name: str
    title: str
    email: str
    linkedin_url: Optional[str] = None
    email_pattern: Optional[str] = None
    is_email_original: Optional[str] = "true"
    mql_score: float = 0.0
    qualification_signals: Optional[str] = None
    status: str = "discovered"


class LeadCreate(LeadBase):
    company_id: int


class Lead(LeadBase):
    id: int
    company_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class OutreachEmailBase(BaseModel):
    subject: str
    body: str
    sent_at: Optional[datetime] = None
    status: str = "draft"


class OutreachEmailCreate(OutreachEmailBase):
    lead_id: int


class OutreachEmail(OutreachEmailBase):
    id: int
    lead_id: int

    class Config:
        from_attributes = True


# Request/Response schemas for APIs
class LeadDiscoveryRequest(BaseModel):
    industry: str = ""  # legacy single; use industries when multiple
    industries: Optional[List[str]] = None  # when set, discovery runs per (industry, country)
    geography: str = ""
    geographies: Optional[List[str]] = None  # when set, used instead of geography split
    size: str = ""
    sizes: Optional[List[str]] = None  # optional filter; first used for labeling if single
    service_types: Optional[List[str]] = None
    limit: int = 10
    cities: Optional[List[str]] = None
    additional_cities: Optional[str] = None
    intent_signal: Optional[str] = "Any"
    strict_sources_only: bool = True
    researcher_name: Optional[str] = None


class LeadQualificationRequest(BaseModel):
    lead_id: int


class ContactIdentificationRequest(BaseModel):
    company_id: int


class OutreachRequest(BaseModel):
    lead_id: int
    template: Optional[str] = None


class OutreachResponse(BaseModel):
    email: OutreachEmail
    mql_score: float


class LeadStats(BaseModel):
    total_leads: int
    high_priority: int
    medium_priority: int
    exploratory: int
    emails_sent: int
    response_rate: float
    avg_mql_score: float
    validated_leads: int
    active_outreach: int
    qualified_mqls: int


# ---------- AI Lead Intelligence (for discovery results) ----------

class LeadSignal(BaseModel):
    id: str
    type: str
    title: str
    description: str
    source: str
    date: str
    strength: str  # strong, moderate, weak


class LeadDecisionMaker(BaseModel):
    id: str
    role: str
    department: str
    relevance_reason: str
    name: Optional[str] = None
    email: Optional[str] = None
    email_confidence: Optional[str] = None  # verified, inferred, pattern-based
    email_pattern: Optional[str] = None  # Pattern used to generate email
    is_email_original: Optional[str] = "true"  # "true" for original, "false" for pattern-generated
    linkedin_url: Optional[str] = None


class LeadUseCase(BaseModel):
    id: str
    title: str
    description: str
    relevance: float


class LeadIntelligence(BaseModel):
    """
    Rich lead intelligence used by the frontend to render cards and detail views.
    This is returned by /api/leads/discover.
    """

    id: int
    company_name: str
    industry: str
    geography: str
    size: str
    website: Optional[str] = None
    description: Optional[str] = None

    priority: str  # High, Medium, Exploratory
    status: str
    mql_score: float
    mql_tag: str  # Cold Lead, Warm Lead, High-Intent Prospect
    outreach_angle: str
    industry_insight: Optional[str] = None   # AI-generated per-company industry insight
    pain_points: Optional[List[str]] = None  # Top-3 industry/company pain points

    signals: List[LeadSignal]
    decision_makers: List[LeadDecisionMaker]
    suggested_use_cases: List[LeadUseCase]


class LeadIntelligenceUpdateRequest(BaseModel):
    company_name: Optional[str] = None
    description: Optional[str] = None
    priority: Optional[str] = None
    status: Optional[str] = None
    outreach_angle: Optional[str] = None
