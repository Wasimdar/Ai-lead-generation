from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional
from urllib.parse import urlparse
import json
import re
from app.schemas.leads import (
    LeadDiscoveryRequest,
    LeadIntelligenceUpdateRequest,
    LeadQualificationRequest,
    ContactIdentificationRequest,
    OutreachRequest,
    OutreachResponse,
    Company,
    Lead,
    OutreachEmail,
    LeadStats,
    LeadIntelligence,
)
from app.models.leads import (
    Company as CompanyModel,
    Lead as LeadModel,
    OutreachEmail as OutreachEmailModel,
    CompanyIntelligence as CompanyIntelligenceModel,
)
from app.utils.database import get_db
from app.services.ai_agents import ai_agents
from app.services.news_service import news_service
from app.services.vector_store import vector_store
from pydantic import BaseModel

router = APIRouter()




NON_COMPANY_KEYWORDS = [
    # Document/report patterns
    r'\[pdf\]', r'market size \d{4}', r'sector study', r'white ?paper',
    r'annual report', r'industry report', r'research paper', r'case study',
    r'formative evaluation', r'mixed methods',
    # News/blog patterns
    r'leans into', r'driving.*transformation', r'harnessing ai in',
    r'tech giants in', r'market \d{4}', r'news article', r'blog post',
    r'press release', r'\d{4} report', r'state of ai', r'survey results',
    r'moonshot', r'ai adoption index', r'ai consulting', r'consulting firm',
    r'service provider', r'software vendor', r'saas provider',
]

NON_COMPANY_SNIPPET_PATTERNS = [
    r'^in \d{4},\s',           # "In 2019, National Health..."
    r'^the \w+ products and',  # "The healthcare products and..."
    r'^in the \w+, artificial',
    r"^\w+'?s \w+ system is undergoing",
    r'^some of the large companies',
    r'^more \w+ leaders are investing',
    r'market reached usd',
    r'projected to hit usd',
    r'growing at a ca?g?r',
    r'moonshots for',          # Rejects "AI Moonshots for..."
    r'adoption index',         # Rejects adoption index reports
    r'harnessing.*ai.*organizations',  # Rejects service provider content
]

AI_VENDOR_KEYWORDS = [
    r'consulting', r'consultancy', r'consulting firm',
    r'ai services', r'ai agency', r'software vendor',
    r'saas provider', r'platform provider', r'solution provider',
    r'implementation partner', r'system integrator', r'systems integrator',
    r'managed services', r'msp', r'staffing', r'recruiting',
]


def _extract_domain(website: str) -> str:
    """
    Normalize a raw website/url into a clean domain name that we can safely
    use as the canonical company identifier, e.g.:
      - "https://www.milkywaysolution.com/about" -> "milkywaysolution.com"
      - "milkywaysolution.com" -> "milkywaysolution.com"
    """
    if not website:
        return ""
    try:
        parsed = urlparse(website if "://" in website else f"https://{website}")
        host = parsed.netloc or parsed.path
        host = host.lower().strip()
        if host.startswith("www."):
            host = host[4:]
        # Strip any stray path segments that may have leaked in
        host = host.split("/", 1)[0]
        return host
    except Exception:
        return website.strip().lower()


def _is_real_company(comp_data: dict) -> bool:
    """
    Returns True only if comp_data looks like a real TARGET CUSTOMER company,
    not an article, PDF, market report, news story, or AI service vendor.
    """
    name = (comp_data.get("name") or "").lower().strip()
    snippet = (comp_data.get("snippet") or comp_data.get("description") or "").lower().strip()

    # Reject names matching document/article patterns
    for pattern in NON_COMPANY_KEYWORDS:
        if re.search(pattern, name, re.IGNORECASE):
            return False

    # Reject if it's an AI service provider/vendor
    for pattern in AI_VENDOR_KEYWORDS:
        if re.search(pattern, name, re.IGNORECASE):
            return False
        if re.search(pattern, snippet[:200], re.IGNORECASE):  # Check first 200 chars of snippet
            return False

    # Reject snippets that read like article intros
    for pattern in NON_COMPANY_SNIPPET_PATTERNS:
        if re.search(pattern, snippet, re.IGNORECASE):
            return False

    # Must have at least 2 words in name (real companies do)
    if len(name.split()) < 2 and len(name) < 5:
        return False

    # Reject if name ends with a year (e.g. "AI Healthcare Report 2023")
    if re.search(r'\b(19|20)\d{2}\b', name):
        return False
    
    # Reject common report/publication patterns
    if re.search(r'\breport\b|\bindex\b|\bsurvey\b|\bstudy\b', name):
        return False

    return True


def _canonical_company_name(comp_data: dict) -> str:
    """
    Derive a stable, human-readable company identifier.

    Priority:
    1) Clean domain extracted from website (e.g. "milkywaysolution.com")
    2) Fallback to the raw name from search results.

    This ensures that in the UI the "lead name" matches the actual company,
    not an article-style title like "A Golden Opportunity for ...".
    """
    website = (comp_data.get("website") or "").strip()
    raw_name = (comp_data.get("name") or "").strip()

    domain = _extract_domain(website)
    if domain:
        return domain

    return raw_name

def _is_placeholder_contact(name: str, email: str) -> bool:
    name_l = (name or "").strip().lower()
    email_l = (email or "").strip().lower()
    if name_l in {"john doe", "jane doe", "primary decision maker", "sample name"}:
        return True
    if "john.doe@" in email_l or "jane.doe@" in email_l:
        return True
    if re.search(r"\b(doe|test|sample)\b", name_l):
        return True
    return False


@router.post("/discover", response_model=List[LeadIntelligence])
async def discover_leads(
    request: LeadDiscoveryRequest, db: Session = Depends(get_db)
):
    """Discover leads based on industry, geography, and size, returning rich AI intelligence."""
    # Use AI agents for discovery
    initial_state = {
        "messages": [],
        "current_task": "discovery",
        "results": {"discovery_request": request.dict()},
    }

    print(f"[Discover] LeadDiscoveryRequest received: {request.dict()}")
    results = ai_agents.run_workflow(initial_state)
    discovered_companies = results.get("discovered_companies", []) or []
    qualified_leads = results.get("qualified_leads", []) or []

    print(
        f"[Discover] AI workflow completed. discovered_companies={len(discovered_companies)}, "
        f"qualified_leads={len(qualified_leads)}"
    )

    if not discovered_companies:
        # Surface a clear error to the frontend instead of silently returning an empty list
        raise HTTPException(
            status_code=400,
            detail=(
                "No companies were discovered for the selected filters. "
                "Try broadening your search (more countries, any size, or different intent)."
            ),
        )

    # Map original company name -> qualified intel for easier lookup.
    # We intentionally key this on the RAW name returned by discovery so we can
    # still attach intelligence even if we later normalize the display name to
    # a clean domain.
    intel_by_name = {
        ql["company"].get("name", ""): ql for ql in qualified_leads if ql.get("company")
    }

    response_items: List[LeadIntelligence] = []

    for comp_data in discovered_companies:
        raw_name = comp_data.get("name", "")
        intel = intel_by_name.get(raw_name, {})

        # Use a canonicalized company name so the UI shows the real company,
        # e.g. "milkywaysolution.com", instead of generic titles.
        canonical_name = _canonical_company_name(comp_data)
        if not canonical_name:
            # If we can't derive any reasonable identifier, skip this entry.
            continue

        # Derive a primary country for this company from the request geography string.
        countries = [c.strip() for c in request.geography.split(",") if c.strip()]
        primary_geo = countries[0] if countries else request.geography

        # Persist minimal company record for later usage (pipeline, outreach hub, etc.)
        company = CompanyModel(
            name=canonical_name,
            industry=request.industry,
            geography=primary_geo,
            size=request.size,
            website=comp_data.get("website", ""),
            description=comp_data.get("snippet", ""),
        )
        db.add(company)
        db.commit()
        db.refresh(company)

        # Persist rich intelligence so other screens (pipeline/outreach/detail) can load it later.
        intelligence = CompanyIntelligenceModel(
            company_id=company.id,
            priority=intel.get("priority", "Medium"),
            status="New",
            mql_score=float(intel.get("mql_score", 70.0)),
            mql_tag=intel.get("mql_tag", "Warm Lead"),
            outreach_angle=intel.get(
                "outreach_angle",
                "AI-discovered opportunity lead. Use this lead as a starting point and refine with your own research.",
            ),
            signals_json=json.dumps(intel.get("signals", []) or []),
            decision_makers_json=json.dumps(intel.get("decision_makers", []) or []),
            suggested_use_cases_json=json.dumps(intel.get("suggested_use_cases", []) or []),
        )
        db.add(intelligence)
        db.commit()

        response_items.append(
            LeadIntelligence(
                id=company.id,
                company_name=company.name,
                industry=company.industry,
                geography=company.geography,
                size=company.size,
                website=company.website,
                description=company.description,
                priority=intel.get("priority", "Medium"),
                status="New",
                mql_score=float(intel.get("mql_score", 70.0)),
                mql_tag=intel.get("mql_tag", "Warm Lead"),
                outreach_angle=intel.get(
                    "outreach_angle",
                    "AI-discovered opportunity lead. Use this lead as a starting point and refine with your own research.",
                ),
                signals=intel.get("signals", []) or [],
                decision_makers=intel.get("decision_makers", []) or [],
                suggested_use_cases=intel.get("suggested_use_cases", []) or [],
            )
        )

    return response_items


@router.get("/recent", response_model=List[LeadIntelligence])
async def get_recent_leads(limit: int = 20, db: Session = Depends(get_db)):
    """
    Return recent leads with persisted intelligence.
    This is the main endpoint frontend should use for Lead Discovery/Pipeline/Outreach/Detail.
    """
    companies = (
        db.query(CompanyModel)
        .order_by(CompanyModel.created_at.desc())
        .limit(limit)
        .all()
    )

    items: List[LeadIntelligence] = []
    for company in companies:
        intel = (
            db.query(CompanyIntelligenceModel)
            .filter(CompanyIntelligenceModel.company_id == company.id)
            .first()
        )

        signals = []
        decision_makers = []
        suggested_use_cases = []
        if intel:
            try:
                signals = json.loads(intel.signals_json or "[]")
            except Exception:
                signals = []
            try:
                decision_makers = json.loads(intel.decision_makers_json or "[]")
            except Exception:
                decision_makers = []
            try:
                suggested_use_cases = json.loads(intel.suggested_use_cases_json or "[]")
            except Exception:
                suggested_use_cases = []
        # Hide old dummy contacts from previously saved runs
        decision_makers = [
            d for d in decision_makers
            if not _is_placeholder_contact(d.get("name", ""), d.get("email", ""))
        ]

        # Use a cleaned display name for the UI so existing leads that were
        # saved with article-style titles (e.g. "A Golden Opportunity for...")
        # are shown as the actual company (domain) when possible.
        display_name = company.name or ""
        if display_name:
            suspicious = len(display_name) > 40 or " for " in display_name.lower()
            if suspicious:
                display_name = _canonical_company_name(
                    {"name": display_name, "website": company.website}
                )

        items.append(
            LeadIntelligence(
                id=company.id,
                company_name=display_name,
                industry=company.industry,
                geography=company.geography,
                size=company.size,
                website=company.website,
                description=company.description,
                priority=intel.priority if intel else "Medium",
                status=intel.status if intel else "New",
                mql_score=float(intel.mql_score) if intel else 70.0,
                mql_tag=intel.mql_tag if intel else "Warm Lead",
                outreach_angle=(
                    intel.outreach_angle
                    if intel and intel.outreach_angle
                    else "AI-discovered opportunity lead. Use this lead as a starting point and refine with your own research."
                ),
                signals=signals,
                decision_makers=decision_makers,
                suggested_use_cases=suggested_use_cases,
            )
        )

    return items


@router.patch("/{lead_id}/intelligence", response_model=LeadIntelligence)
async def update_lead_intelligence(
    lead_id: int, request: LeadIntelligenceUpdateRequest, db: Session = Depends(get_db)
):
    """
    Human-in-the-loop endpoint: verify/edit/reject a discovered lead and persist intelligence updates.
    """
    company = db.query(CompanyModel).filter(CompanyModel.id == lead_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Lead/company not found")

    intel = (
        db.query(CompanyIntelligenceModel)
        .filter(CompanyIntelligenceModel.company_id == company.id)
        .first()
    )
    if not intel:
        intel = CompanyIntelligenceModel(company_id=company.id)
        db.add(intel)
        db.commit()
        db.refresh(intel)

    if request.company_name is not None:
        company.name = request.company_name.strip() or company.name
    if request.description is not None:
        company.description = request.description
    if request.priority is not None:
        intel.priority = request.priority
    if request.status is not None:
        intel.status = request.status
        # Trigger company-specific research when a lead is validated
        if request.status == "Validated":
            try:
                from app.services.news_service import news_service
                research_summary = news_service.get_company_research_summary(
                    company_name=company.name,
                    industry=company.industry,
                    website=company.website,
                    description=company.description
                )
                # We could store this in a new field, but for now let's see if we can 
                # return it or if the frontend should just fetch it.
                # The prompt says "it should be genrated when user validates it from ui"
                # For now, let's just make sure the industry-research endpoint can handle it.
                print(f"[LeadUpdate] Triggered research for validated lead: {company.name}")
            except Exception as e:
                print(f"[LeadUpdate] Failed to trigger research: {e}")

    db.commit()
    db.refresh(company)
    db.refresh(intel)

    def _safe_load(raw: str):
        try:
            return json.loads(raw or "[]")
        except Exception:
            return []

    decision_makers = _safe_load(intel.decision_makers_json)
    decision_makers = [
        d
        for d in decision_makers
        if not _is_placeholder_contact(d.get("name", ""), d.get("email", ""))
    ]

    display_name = company.name or ""
    if display_name:
        suspicious = len(display_name) > 40 or " for " in display_name.lower()
        if suspicious:
            display_name = _canonical_company_name(
                {"name": display_name, "website": company.website}
            )

    return LeadIntelligence(
        id=company.id,
        company_name=display_name,
        industry=company.industry,
        geography=company.geography,
        size=company.size,
        website=company.website,
        description=company.description,
        priority=intel.priority or "Medium",
        status=intel.status or "New",
        mql_score=float(intel.mql_score or 70.0),
        mql_tag=intel.mql_tag or "Warm Lead",
        outreach_angle=(
            intel.outreach_angle
            or "AI-discovered opportunity lead. Use this lead as a starting point and refine with your own research."
        ),
        signals=_safe_load(intel.signals_json),
        decision_makers=decision_makers,
        suggested_use_cases=_safe_load(intel.suggested_use_cases_json),
    )

@router.post("/qualify/{lead_id}")
async def qualify_lead(lead_id: int, db: Session = Depends(get_db)):
    """Qualify a specific lead"""
    lead = db.query(LeadModel).filter(LeadModel.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    
    # Use AI for qualification
    initial_state = {
        "messages": [],
        "current_task": "qualification",
        "results": {"lead": lead}
    }
    
    # Simplified: just update status
    lead.status = "qualified"
    lead.mql_score = 80.0  # Would be calculated by AI
    db.commit()
    
    return {"message": "Lead qualified", "mql_score": lead.mql_score}

@router.post("/identify-contacts/{company_id}")
async def identify_contacts(company_id: int, db: Session = Depends(get_db)):
    """Identify key contacts for a company"""
    company = db.query(CompanyModel).filter(CompanyModel.id == company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")
    
    # Use AI for contact identification
    initial_state = {
        "messages": [],
        "current_task": "contact_identification",
        "results": {"company": company}
    }
    
    results = ai_agents.run_workflow(initial_state)
    contacts = results.get("identified_contacts", [])
    
    return {"contacts": contacts}

@router.post("/outreach", response_model=OutreachResponse)
async def generate_outreach(request: OutreachRequest, db: Session = Depends(get_db)):
    """Generate personalized outreach email"""
    lead = db.query(LeadModel).filter(LeadModel.id == request.lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    
    # Use AI for outreach generation
    initial_state = {
        "messages": [],
        "current_task": "outreach",
        "results": {"lead": lead, "template": request.template}
    }
    
    results = ai_agents.run_workflow(initial_state)
    outreach_data = results.get("outreach_emails", [{}])[0]
    
    # Create outreach email
    outreach_email = OutreachEmailModel(
        lead_id=lead.id,
        subject=outreach_data.get("subject", "AI Leads Mining Opportunity"),
        body=outreach_data.get("body", "Generated email content"),
        status="draft"
    )
    db.add(outreach_email)
    db.commit()
    db.refresh(outreach_email)
    
    # Update lead MQL score
    lead.mql_score = outreach_data.get("mql_score", 75.0)
    db.commit()
    
    return OutreachResponse(
        email=outreach_email,
        mql_score=lead.mql_score
    )

@router.get("/companies", response_model=List[Company])
async def get_companies(db: Session = Depends(get_db)):
    """Get all companies"""
    companies = db.query(CompanyModel).all()
    return companies

@router.get("/leads", response_model=List[Lead])
async def get_leads(db: Session = Depends(get_db)):
    """Get all leads"""
    leads = db.query(LeadModel).all()
    return leads


@router.get("/stats", response_model=LeadStats)
async def get_lead_stats(db: Session = Depends(get_db)):
    """
    Aggregate statistics for dashboard.
    Buckets priority based on MQL score and status based on lead lifecycle.
    """
    total_leads = db.query(func.count(CompanyIntelligenceModel.id)).scalar() or 0

    avg_mql_score = db.query(func.avg(CompanyIntelligenceModel.mql_score)).scalar() or 0.0

    high_priority = (
        db.query(func.count(CompanyIntelligenceModel.id))
        .filter(CompanyIntelligenceModel.mql_score >= 80)
        .scalar()
        or 0
    )
    medium_priority = (
        db.query(func.count(CompanyIntelligenceModel.id))
        .filter(
            CompanyIntelligenceModel.mql_score >= 50,
            CompanyIntelligenceModel.mql_score < 80,
        )
        .scalar()
        or 0
    )
    exploratory = total_leads - high_priority - medium_priority

    emails_sent = (
        db.query(func.count(OutreachEmailModel.id))
        .filter(OutreachEmailModel.status.in_(["sent", "opened", "replied"]))
        .scalar()
        or 0
    )

    # Simple approximation: percentage of leads that have at least one non-zero MQL score
    leads_with_score = (
        db.query(func.count(CompanyIntelligenceModel.id))
        .filter(CompanyIntelligenceModel.mql_score > 0)
        .scalar()
        or 0
    )
    response_rate = (
        float(leads_with_score) / float(total_leads) * 100.0 if total_leads > 0 else 0.0
    )

    validated_leads = (
        db.query(func.count(CompanyIntelligenceModel.id))
        .filter(CompanyIntelligenceModel.status.in_(["Validated", "Contacted", "Responded"]))
        .scalar()
        or 0
    )

    return LeadStats(
        total_leads=total_leads,
        high_priority=high_priority,
        medium_priority=medium_priority,
        exploratory=exploratory,
        emails_sent=emails_sent,
        response_rate=response_rate,
        avg_mql_score=avg_mql_score,
        validated_leads=validated_leads,
    )


@router.get("/industry-research/{industry}")
async def get_industry_research(
    industry: str,
    company_name: Optional[str] = None,
    website: Optional[str] = None,
    description: Optional[str] = None,
):
    """
    Get AI-generated industry or company research summary.
    If company_name is provided, generates company-specific research.
    """
    from app.services.news_service import news_service
    from app.services.vector_store import vector_store
    from datetime import datetime
    
    try:
        if company_name:
            summary = news_service.get_company_research_summary(
                company_name=company_name,
                industry=industry,
                website=website,
                description=description
            )
        else:
            summary = news_service.get_industry_research_summary(
                industry=industry,
                topics=["AI adoption", "digital transformation", "technology trends"],
            )
        use_cases = vector_store.get_by_industry(industry, limit=5)
        
        return {
            "industry": industry,
            "research_summary": summary,
            "relevant_use_cases": use_cases,
            "generated_at": str(datetime.utcnow()),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Industry research generation failed: {str(e)}")




        