"""Company-fit and decision-maker analysis endpoints."""
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session

from app.schemas import (
    CompanyFitRequest,
    CompanyFitResponse,
    DecisionMakerAnalysisRequest,
    DecisionMakerAnalysisResponse,
)
from app.services.outreach_agent import analyze_company_fit, analyze_decision_makers
from app.services.outreach_service import build_company_context_from_docs
from app.utils.database import get_db
from app.models.company_data import CompanyData

router = APIRouter()


@router.post("/company-fit", response_model=CompanyFitResponse)
async def company_fit_endpoint(
    request: CompanyFitRequest,
    db: Session = Depends(get_db),
):
    """
    Analyze how our company (based on crawled website data) can help a specific lead.
    """
    try:
        docs: list[CompanyData] = (
            db.query(CompanyData)
            .filter(CompanyData.crawl_status == "completed")
            .order_by(CompanyData.crawled_at.desc())
            .limit(3)
            .all()
        )

        if not docs:
            raise HTTPException(
                status_code=400,
                detail="No company data found. Crawl your website first in the Company Crawler tab.",
            )

        company_context = build_company_context_from_docs(docs, max_chars=3000)
        raw = await analyze_company_fit(request, company_context)
        return raw
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Company-fit analysis failed: {str(e)}")


@router.post("/decision-makers", response_model=DecisionMakerAnalysisResponse)
async def decision_maker_analysis_endpoint(
    request: DecisionMakerAnalysisRequest,
    db: Session = Depends(get_db),
):
    """
    Role-level Decision-Maker Identification.
    Returns which senior roles to approach and why.
    """
    try:
        docs: list[CompanyData] = (
            db.query(CompanyData)
            .filter(CompanyData.crawl_status == "completed")
            .order_by(CompanyData.crawled_at.desc())
            .limit(3)
            .all()
        )

        our_company_context = ""
        if docs:
            our_company_context = build_company_context_from_docs(docs, max_chars=2500)

        return await analyze_decision_makers(request, our_company_context)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Decision-maker analysis failed: {str(e)}",
        )
