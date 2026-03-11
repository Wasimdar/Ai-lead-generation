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
from app.services.feedback_service import feedback_bias_for_segment, record_feedback
from pydantic import BaseModel

router = APIRouter()


# ---------------------------------------------------------------------------
# Shared utilities
# ---------------------------------------------------------------------------

def _extract_domain(website: str) -> str:
    """
    Normalize a raw website/url into a clean domain name, e.g.:
      "https://www.example.com/about" -> "example.com"
    """
    if not website:
        return ""
    try:
        parsed = urlparse(website if "://" in website else f"https://{website}")
        host = (parsed.netloc or parsed.path).lower().strip()
        if host.startswith("www."):
            host = host[4:]
        host = host.split("/", 1)[0]
        return host
    except Exception:
        return website.strip().lower()


def _canonical_company_name(comp_data: dict) -> str:
    """
    Derive a stable display name for a company.
    Prefers clean domain over raw search-result title.
    """
    domain = _extract_domain((comp_data.get("website") or "").strip())
    if domain:
        return domain
    return (comp_data.get("name") or "").strip()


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


def _safe_load(raw: str) -> list:
    try:
        return json.loads(raw or "[]")
    except Exception:
        return []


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

    for comp_data in discovered_companies:
        raw_name = comp_data.get("name", "")
        intel = intel_by_name.get(raw_name, {})

        canonical_name = _canonical_company_name(comp_data)
        if not canonical_name:
            continue

        countries = [c.strip() for c in request.geography.split(",") if c.strip()]
        primary_geo = countries[0] if countries else request.geography

        # Persist company record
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

        # Compute a small bias based on historical feedback for this segment
        feedback_bias = feedback_bias_for_segment(
            db, industry=request.industry, size=request.size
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
                mql_score=adjusted_mql,
                mql_tag=intel.get("mql_tag", "Warm Lead"),
                outreach_angle=intel.get(
                    "outreach_angle",
                    "AI-discovered opportunity lead. Refine with your own research.",
                ),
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
            if not _is_placeholder_contact(d.get("name", ""), d.get("email", ""))
        ]

        # Fix any article-style names saved by old code
        display_name = company.name or ""
        if display_name and (len(display_name) > 40 or " for " in display_name.lower()):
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
                    intel.outreach_angle if intel and intel.outreach_angle
                    else "AI-discovered opportunity lead. Refine with your own research."
                ),
                signals=signals,
                decision_makers=decision_makers,
                suggested_use_cases=suggested_use_cases,
            )
        )

    return items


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
        if not _is_placeholder_contact(d.get("name", ""), d.get("email", ""))
    ]

    display_name = company.name or ""
    if display_name and (len(display_name) > 40 or " for " in display_name.lower()):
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
            or "AI-discovered opportunity lead. Refine with your own research."
        ),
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