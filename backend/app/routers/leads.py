from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional
import json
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
    DiscoveryJob as DiscoveryJobModel,
)
from app.utils.database import get_db

# ── FIXED IMPORT ──────────────────────────────────────────────────────────────
# Previously: from app.services.ai_agents import ai_agents  ← caused ImportError
# The monolithic ai_agents.py has been split into app/agents/. Import from there.
from app.agents import ai_agents
# ─────────────────────────────────────────────────────────────────────────────

from app.services.news_service import news_service
from app.services.vector_store import vector_store
from app.services.feedback_service import (
    feedback_bias_for_segment,
    record_feedback,
    preferred_signal_types_for_segment,
    get_feedback_profile,
)
from app.services.crm_service import get_crm_client_from_settings
from app.services.outreach_service import build_crm_export_data
from app.services.settings_service import settings_service
from app.utils.domain import extract_domain
from app.utils.contacts import is_placeholder_contact
from pydantic import BaseModel

router = APIRouter()


# ---------------------------------------------------------------------------
# Shared utilities
# ---------------------------------------------------------------------------

import re as _re

_GENERIC_PAGE_NAMES = frozenset({
    "home", "homepage", "welcome", "index", "main", "default",
    "page", "site", "web", "untitled", "about", "about us",
    "contact", "contact us", "services", "products", "news", "blog",
})

# Words that suggest a string is a sentence/description rather than a company name
_SENTENCE_INDICATORS = frozenset({
    "a", "an", "the", "is", "are", "was", "we", "our", "us", "to",
    "of", "and", "for", "in", "on", "at", "with", "by", "this",
    "that", "plans", "insurance", "pioneer", "leader", "dedicated",
    "providing", "helping", "delivering", "explore", "let", "explore",
})


def _looks_like_sentence(name: str) -> bool:
    """Return True when name looks more like a tagline than a company name."""
    words = name.lower().split()
    if len(words) >= 5:
        return True
    if len(words) >= 3:
        return sum(1 for w in words if w in _SENTENCE_INDICATORS) >= 2
    return False


def _clean_display_name(name: str) -> str:
    """
    Clean a stored company name that may have been scraped incorrectly.
    - Strip 'Welcome to ' prefix
    - Take part before ':' when right side is a tagline (2+ words)
    Returns the cleaned name, or empty string if it should be discarded.
    """
    name = name.strip()

    # Strip "Welcome to " prefix
    name = _re.sub(r"^welcome\s+to\s+", "", name, flags=_re.IGNORECASE).strip()

    # Split on ':' — take left side when right side is a descriptive tagline
    if ":" in name:
        left, _, right = name.partition(":")
        if len(right.strip().split()) >= 2:
            name = left.strip()

    if not name or len(name) <= 2:
        return ""
    if name.lower() in _GENERIC_PAGE_NAMES:
        return ""
    if _looks_like_sentence(name):
        return ""
    return name


def _canonical_company_name(comp_data: dict) -> str:
    """
    Return the best displayable company name.
    - Cleans up scraped noise (Welcome to …, taglines, generic words)
    - Falls back to domain stem when name is missing or unclean
    """
    raw = (comp_data.get("name") or "").strip()
    name = _clean_display_name(raw)

    if name:
        return name  # ✅ "McKesson Canada", "UnitedHealth Group", "Amgen Canada"

    # Fall back to domain stem: "mckesson.ca" → "Mckesson"
    domain = extract_domain((comp_data.get("website") or "").strip())
    if domain:
        stem = domain.split(".")[0]
        return stem.capitalize()

    return raw  # last resort

def _safe_load(raw: str) -> list:
    try:
        return json.loads(raw or "[]")
    except Exception:
        return []


def _auto_export_validated_lead_to_crm(
    db,
    company: "CompanyModel",
    intel: "CompanyIntelligenceModel",
) -> None:
    """Silently auto-export a validated lead to CRM if one is connected."""
    try:
        user_settings = settings_service.get_settings(db)
        crm_client = get_crm_client_from_settings(user_settings)
        if not crm_client:
            return

        decision_makers = _safe_load(intel.decision_makers_json if intel else "[]")
        primary_contact = decision_makers[0] if decision_makers else {}

        crm_data = build_crm_export_data(
            company_name=company.name,
            contact_name=primary_contact.get("name") or primary_contact.get("role") or "Decision Maker",
            contact_email=primary_contact.get("email"),
            industry=company.industry or "General",
            mql_score=int(intel.mql_score) if intel and intel.mql_score else 70,
            qualification_tag=intel.mql_tag if intel and intel.mql_tag else "Warm Lead",
            outreach_angle=intel.outreach_angle if intel else None,
            geography=company.geography,
            website=company.website,
        )
        result = crm_client.upsert_contact(crm_data)
        if result.is_connected and result.success:
            print(f"[AutoCRM] Auto-exported validated lead '{company.name}' to CRM")
        elif result.is_connected:
            print(f"[AutoCRM] CRM export failed for '{company.name}': {result.error}")
    except Exception as e:
        print(f"[AutoCRM] Silent auto-CRM export failed for '{company.name}': {e}")


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.post("/discover", response_model=List[LeadIntelligence])
async def discover_leads(
    request: LeadDiscoveryRequest, db: Session = Depends(get_db)
):
    """Discover leads based on industry, geography, and size, returning rich AI intelligence."""
    initial_state = {
        "messages": [],
        "current_task": "discovery",
        "results": {"discovery_request": request.dict()},
    }

    print(f"[Discover] LeadDiscoveryRequest received: {request.dict()}")

    # Enrich initial state with feedback profile for the primary segment
    primary_industry = (
        (request.industries[0] if request.industries else None)
        or request.industry or "General"
    )
    primary_size = (
        (request.sizes[0] if request.sizes else None)
        or request.size or "Mid-Market"
    )
    feedback_profile = get_feedback_profile(db, primary_industry, primary_size)
    initial_state["results"]["feedback_profile"] = feedback_profile
    print(f"[Discover] Feedback profile for {primary_industry}/{primary_size}: {feedback_profile}")

    results = ai_agents.run_workflow(initial_state)
    discovered_companies = results.get("discovered_companies", []) or []
    qualified_leads = results.get("qualified_leads", []) or []

    print(
        f"[Discover] AI workflow completed. "
        f"discovered_companies={len(discovered_companies)}, "
        f"qualified_leads={len(qualified_leads)}"
    )

    if not discovered_companies:
        raise HTTPException(
            status_code=400,
            detail=(
                "No companies were discovered for the selected filters. "
                "Try broadening your search (more countries, any size, or different intent)."
            ),
        )

    # Map raw company name -> qualified intel for lookup
    intel_by_name = {
        ql["company"].get("name", ""): ql
        for ql in qualified_leads
        if ql.get("company")
    }

    response_items: List[LeadIntelligence] = []

    # Resolve geography list for fallback when comp has no geography tag
    if getattr(request, "geographies", None) and request.geographies:
        countries_list = list(request.geographies)
    else:
        countries_list = [c.strip() for c in (request.geography or "").split(",") if c.strip()]
    default_geo = countries_list[0] if countries_list else (request.geography or "North America")
    req_industries = getattr(request, "industries", None)
    req_sizes = getattr(request, "sizes", None)
    default_industry = (req_industries[0] if req_industries else None) or getattr(request, "industry", None) or "BFSI"
    default_size = (req_sizes[0] if req_sizes else None) or getattr(request, "size", None) or "Mid-Market"

    for comp_data in discovered_companies:
        raw_name = comp_data.get("name", "")
        intel = intel_by_name.get(raw_name, {})

        canonical_name = _canonical_company_name(comp_data)
        if not canonical_name:
            continue

        comp_industry = comp_data.get("industry") or default_industry
        comp_geography = comp_data.get("geography") or default_geo

        # Persist company record
        company = CompanyModel(
            name=canonical_name,
            industry=comp_industry,
            geography=comp_geography,
            size=default_size,
            website=comp_data.get("website", ""),
            description=comp_data.get("snippet", ""),
        )
        db.add(company)
        db.commit()
        db.refresh(company)

        # Compute a small bias based on historical feedback for this segment
        feedback_bias = feedback_bias_for_segment(
            db, industry=comp_industry, size=default_size
        )
        base_mql = float(intel.get("mql_score", 70.0))
        adjusted_mql = max(0.0, min(100.0, base_mql + feedback_bias))

        # Persist intelligence
        intelligence = CompanyIntelligenceModel(
            company_id=company.id,
            priority=intel.get("priority", "Medium"),
            status="New",
            mql_score=adjusted_mql,
            mql_tag=intel.get("mql_tag", "Warm Lead"),
            outreach_angle=intel.get(
                "outreach_angle",
                "AI-discovered opportunity lead. Refine with your own research.",
            ),
            industry_insight=intel.get("industry_insight", "") or "",
            pain_points_json=json.dumps(intel.get("pain_points", []) or []),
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
                mql_score=round(adjusted_mql, 1),
                mql_tag=intel.get("mql_tag", "Warm Lead"),
                outreach_angle=intel.get(
                    "outreach_angle",
                    "AI-discovered opportunity lead. Refine with your own research.",
                ),
                industry_insight=intel.get("industry_insight", "") or None,
                pain_points=intel.get("pain_points", []) or None,
                signals=intel.get("signals", []) or [],
                decision_makers=intel.get("decision_makers", []) or [],
                suggested_use_cases=intel.get("suggested_use_cases", []) or [],
            )
        )

    return response_items


@router.get("/recent", response_model=List[LeadIntelligence])
async def get_recent_leads(limit: int = 20, db: Session = Depends(get_db)):
    """Return recent leads with persisted intelligence."""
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

        signals = _safe_load(intel.signals_json if intel else "[]")
        decision_makers = _safe_load(intel.decision_makers_json if intel else "[]")
        suggested_use_cases = _safe_load(intel.suggested_use_cases_json if intel else "[]")

        # Strip placeholder contacts from previously saved runs
        decision_makers = [
            d for d in decision_makers
            if not is_placeholder_contact(d.get("name", ""), d.get("email", ""))
        ]

        # Always run through canonical cleaner — catches Welcome to…, taglines, generics
        display_name = _canonical_company_name(
            {"name": company.name or "", "website": company.website}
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
                    intel.outreach_angle if intel and intel.outreach_angle
                    else "AI-discovered opportunity lead. Refine with your own research."
                ),
                industry_insight=(intel.industry_insight if intel and intel.industry_insight else None),
                pain_points=(_safe_load(intel.pain_points_json) if intel and intel.pain_points_json else None),
                signals=signals,
                decision_makers=decision_makers,
                suggested_use_cases=suggested_use_cases,
            )
        )

    return items


@router.get("/top", response_model=List[LeadIntelligence])
async def get_top_leads(limit: int = 4, db: Session = Depends(get_db)):
    """Return top leads by MQL score (filtered by high priority threshold)."""
    # Fetch companies joined with intelligence, ordered by mql_score desc
    results = (
        db.query(CompanyModel, CompanyIntelligenceModel)
        .join(CompanyModel.intelligence)
        .filter(CompanyIntelligenceModel.mql_score >= 80)
        .order_by(CompanyIntelligenceModel.mql_score.desc())
        .limit(limit)
        .all()
    )

    items: List[LeadIntelligence] = []
    for company, intel in results:
        signals = _safe_load(intel.signals_json if intel else "[]")
        decision_makers = _safe_load(intel.decision_makers_json if intel else "[]")
        suggested_use_cases = _safe_load(intel.suggested_use_cases_json if intel else "[]")

        decision_makers = [
            d for d in decision_makers
            if not is_placeholder_contact(d.get("name", ""), d.get("email", ""))
        ]

        display_name = _canonical_company_name(
            {"name": company.name or "", "website": company.website}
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
                priority=intel.priority if intel else "High",  # If mql_score >= 80, it's High
                status=intel.status if intel else "New",
                mql_score=float(intel.mql_score) if intel else 80.0,
                mql_tag=intel.mql_tag if intel else "High-Intent Prospect",
                outreach_angle=(
                    intel.outreach_angle if intel and intel.outreach_angle
                    else "AI-discovered opportunity lead. Refine with your own research."
                ),
                industry_insight=(intel.industry_insight if intel and intel.industry_insight else None),
                pain_points=(_safe_load(intel.pain_points_json) if intel and intel.pain_points_json else None),
                signals=signals,
                decision_makers=decision_makers,
                suggested_use_cases=suggested_use_cases,
            )
        )

    return items


@router.get("/stats", response_model=LeadStats)
async def get_lead_stats(db: Session = Depends(get_db)):
    """Aggregate statistics for dashboard."""
    total_leads = db.query(func.count(CompanyIntelligenceModel.id)).scalar() or 0
    avg_mql_score = db.query(func.avg(CompanyIntelligenceModel.mql_score)).scalar() or 0.0
    high_priority = (
        db.query(func.count(CompanyIntelligenceModel.id))
        .filter(CompanyIntelligenceModel.mql_score >= 80)
        .scalar() or 0
    )
    medium_priority = (
        db.query(func.count(CompanyIntelligenceModel.id))
        .filter(
            CompanyIntelligenceModel.mql_score >= 50,
            CompanyIntelligenceModel.mql_score < 80,
        )
        .scalar() or 0
    )
    exploratory = total_leads - high_priority - medium_priority
    emails_sent = (
        db.query(func.count(OutreachEmailModel.id))
        .filter(OutreachEmailModel.status.in_(["sent", "opened", "replied"]))
        .scalar() or 0
    )
    leads_with_score = (
        db.query(func.count(CompanyIntelligenceModel.id))
        .filter(CompanyIntelligenceModel.mql_score > 0)
        .scalar() or 0
    )
    response_rate = (
        float(leads_with_score) / float(total_leads) * 100.0
        if total_leads > 0 else 0.0
    )
    validated_leads = (
        db.query(func.count(CompanyIntelligenceModel.id))
        .filter(
            CompanyIntelligenceModel.status.in_(["Validated", "Contacted", "Responded"])
        )
        .scalar() or 0
    )
    active_outreach = (
        db.query(func.count(OutreachEmailModel.id))
        .filter(OutreachEmailModel.status.in_(["sent", "opened", "replied"]))
        .scalar() or 0
    )
    qualified_mqls = (
        db.query(func.count(CompanyIntelligenceModel.id))
        .filter(CompanyIntelligenceModel.status == "Validated")
        .scalar() or 0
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
        active_outreach=active_outreach,
        qualified_mqls=qualified_mqls,
    )


@router.get("/{lead_id}", response_model=LeadIntelligence)
async def get_lead_by_id(lead_id: int, db: Session = Depends(get_db)):
    """Get detailed intelligence for a single lead by company ID."""
    company = db.query(CompanyModel).filter(CompanyModel.id == lead_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Lead not found")

    intel = (
        db.query(CompanyIntelligenceModel)
        .filter(CompanyIntelligenceModel.company_id == company.id)
        .first()
    )

    signals = _safe_load(intel.signals_json if intel and intel.signals_json else "[]")
    decision_makers = _safe_load(intel.decision_makers_json if intel and intel.decision_makers_json else "[]")
    suggested_use_cases = _safe_load(intel.suggested_use_cases_json if intel and intel.suggested_use_cases_json else "[]")

    decision_makers = [
        d for d in decision_makers
        if not is_placeholder_contact(d.get("name", ""), d.get("email", ""))
    ]

    display_name = _canonical_company_name({"name": company.name or "", "website": company.website})

    return LeadIntelligence(
        id=company.id,
        company_name=display_name,
        industry=company.industry,
        geography=company.geography,
        size=company.size,
        website=company.website,
        description=company.description,
        priority=(intel.priority if intel else "Medium"),
        status=(intel.status if intel else "New"),
        mql_score=float(intel.mql_score) if intel and intel.mql_score is not None else 70.0,
        mql_tag=(intel.mql_tag if intel else "Warm Lead"),
        outreach_angle=(intel.outreach_angle if intel and intel.outreach_angle else "AI-discovered opportunity lead. Refine with your own research."),
        industry_insight=(intel.industry_insight if intel and intel.industry_insight else None),
        pain_points=(_safe_load(intel.pain_points_json) if intel and intel.pain_points_json else None),
        signals=signals,
        decision_makers=decision_makers,
        suggested_use_cases=suggested_use_cases,
    )


@router.patch("/{lead_id}/intelligence", response_model=LeadIntelligence)
async def update_lead_intelligence(
    lead_id: int,
    request: LeadIntelligenceUpdateRequest,
    db: Session = Depends(get_db),
):
    """Human-in-the-loop: verify/edit/reject a discovered lead."""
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
    feedback_event_type = None
    if request.status is not None:
        old_status = intel.status
        intel.status = request.status
        if request.status == "Validated":
            feedback_event_type = "validated"
            try:
                news_service.get_company_research_summary(
                    company_name=company.name,
                    industry=company.industry,
                    website=company.website,
                    description=company.description,
                )
                print(f"[LeadUpdate] Triggered research for validated lead: {company.name}")
            except Exception as e:
                print(f"[LeadUpdate] Failed to trigger research: {e}")
            # Auto-export to CRM on validation
            _auto_export_validated_lead_to_crm(db, company, intel)
        elif request.status == "Rejected":
            feedback_event_type = "rejected"

    # If the user changed core descriptive fields without explicitly validating/rejecting,
    # treat this as an "edited" feedback event.
    if feedback_event_type is None and (
        request.company_name is not None
        or request.description is not None
        or request.priority is not None
    ):
        feedback_event_type = "edited"

    db.commit()
    db.refresh(company)
    db.refresh(intel)

    # Record feedback snapshot for learning purposes.
    if feedback_event_type is not None:
        record_feedback(db, company, intel, feedback_event_type)  # type: ignore[arg-type]

    decision_makers = _safe_load(intel.decision_makers_json)
    decision_makers = [
        d for d in decision_makers
        if not is_placeholder_contact(d.get("name", ""), d.get("email", ""))
    ]

    # Always run through canonical cleaner — catches Welcome to…, taglines, generics
    display_name = _canonical_company_name(
        {"name": company.name or "", "website": company.website}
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
            or "AI-discovered opportunity lead. Refine with your own research."
        ),
        industry_insight=intel.industry_insight or None,
        pain_points=(_safe_load(intel.pain_points_json) if intel.pain_points_json else None),
        signals=_safe_load(intel.signals_json),
        decision_makers=decision_makers,
        suggested_use_cases=_safe_load(intel.suggested_use_cases_json),
    )


@router.post("/qualify/{lead_id}")
async def qualify_lead(lead_id: int, db: Session = Depends(get_db)):
    """Qualify a specific lead."""
    lead = db.query(LeadModel).filter(LeadModel.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    lead.status = "qualified"
    lead.mql_score = 80.0
    db.commit()
    return {"message": "Lead qualified", "mql_score": lead.mql_score}


@router.post("/identify-contacts/{company_id}")
async def identify_contacts(company_id: int, db: Session = Depends(get_db)):
    """Identify key contacts for a company."""
    company = db.query(CompanyModel).filter(CompanyModel.id == company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")
    initial_state = {
        "messages": [],
        "current_task": "contact_identification",
        "results": {"company": company},
    }
    results = ai_agents.run_workflow(initial_state)
    return {"contacts": results.get("identified_contacts", [])}


@router.post("/outreach", response_model=OutreachResponse)
async def generate_outreach(request: OutreachRequest, db: Session = Depends(get_db)):
    """Generate personalized outreach email."""
    lead = db.query(LeadModel).filter(LeadModel.id == request.lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    initial_state = {
        "messages": [],
        "current_task": "outreach",
        "results": {"lead": lead, "template": request.template},
    }
    results = ai_agents.run_workflow(initial_state)
    outreach_data = results.get("outreach_emails", [{}])[0]

    outreach_email = OutreachEmailModel(
        lead_id=lead.id,
        subject=outreach_data.get("subject", "AI Leads Mining Opportunity"),
        body=outreach_data.get("body", "Generated email content"),
        status="draft",
    )
    db.add(outreach_email)
    db.commit()
    db.refresh(outreach_email)

    lead.mql_score = outreach_data.get("mql_score", 75.0)
    db.commit()

    return OutreachResponse(email=outreach_email, mql_score=lead.mql_score)


@router.get("/companies", response_model=List[Company])
async def get_companies(db: Session = Depends(get_db)):
    """Get all companies."""
    return db.query(CompanyModel).all()


@router.get("/leads", response_model=List[Lead])
async def get_leads(db: Session = Depends(get_db)):
    """Get all leads."""
    return db.query(LeadModel).all()





@router.get("/feedback-profile")
async def get_feedback_profile_endpoint(
    industry: str,
    size: str = "Mid-Market",
    db: Session = Depends(get_db),
):
    """Return the feedback learning profile for a segment (used by UI to show learning status)."""
    return get_feedback_profile(db, industry, size)


@router.get("/industry-research/{industry}")
async def get_industry_research(
    industry: str,
    company_name: Optional[str] = None,
    website: Optional[str] = None,
    description: Optional[str] = None,
):
    """AI-generated industry or company research summary."""
    from datetime import datetime

    try:
        if company_name:
            summary = news_service.get_company_research_summary(
                company_name=company_name,
                industry=industry,
                website=website,
                description=description,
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
        raise HTTPException(
            status_code=500,
            detail=f"Industry research generation failed: {str(e)}",
        )