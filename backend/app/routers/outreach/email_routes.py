"""Email generation, send, and schedule endpoints."""
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session

from app.schemas import (
    OutreachRequest,
    EmailDraft,
    OutreachActionRequest,
    OutreachActionResponse,
    CompanyFitRequest,
    CompanyFitResponse,
)
from app.services.outreach_agent import generate_outreach, analyze_company_fit
from app.services.outreach_service import (
    build_company_context_from_docs,
    build_contact_block_from_docs,
)
from app.services.email_service import get_email_sender
from app.utils.database import get_db
from app.models.company_data import CompanyData
from app.models.leads import OutreachEmail as OutreachEmailModel

router = APIRouter()


@router.post("/generate", response_model=EmailDraft)
async def generate_email_endpoint(
    request: OutreachRequest,
    db: Session = Depends(get_db),
):
    """
    Generate a personalized outreach email.
    Pulls crawled company data, runs company-fit analysis, and feeds context into the generator.
    """
    try:
        company_fit: CompanyFitResponse | None = None
        our_company_context: str | None = None
        contact_block: str | None = None
        our_company_name: str | None = None

        docs: list[CompanyData] = (
            db.query(CompanyData)
            .filter(CompanyData.crawl_status == "completed")
            .order_by(CompanyData.crawled_at.desc())
            .limit(3)
            .all()
        )

        if docs:
            our_company_context = build_company_context_from_docs(docs, max_chars=2500)
            contact_block, our_company_name = build_contact_block_from_docs(docs)

            fit_request = CompanyFitRequest(
                lead_company_name=request.company_name,
                lead_industry=request.industry,
                lead_description=request.company_context or "",
                lead_outreach_angle=request.outreach_angle,
            )
            try:
                company_fit = await analyze_company_fit(fit_request, our_company_context)
            except Exception as e:
                print(f"[Outreach] Company-fit analysis failed inside /generate: {e}")
                company_fit = None

        email = await generate_outreach(
            request,
            company_fit=company_fit,
            our_company_context=our_company_context,
            contact_block=contact_block,
            our_company_name=our_company_name,
            db=db,
        )
        return email
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/send", response_model=OutreachActionResponse)
async def send_email_endpoint(
    request: OutreachActionRequest,
    db: Session = Depends(get_db),
):
    """Approve & send - records to DB and optionally sends via email service."""
    try:
        print(
            f"[Outreach] SEND requested for company='{request.company_name}', "
            f"contact='{request.contact_name}', subject='{request.subject[:80]}', "
            f"email='{request.contact_email or 'n/a'}'"
        )
        lead_id = request.lead_id if request.lead_id and request.lead_id > 0 else None
        outreach_email = OutreachEmailModel(
            lead_id=lead_id,
            subject=request.subject,
            body=request.body,
            status="sent",
        )
        db.add(outreach_email)
        db.commit()

        if request.contact_email:
            sender = get_email_sender()
            sender.send(request.contact_email, request.subject, request.body)
        return OutreachActionResponse(
            status="sent",
            message="Email approved and marked as sent.",
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/schedule", response_model=OutreachActionResponse)
async def schedule_email_endpoint(
    request: OutreachActionRequest,
    db: Session = Depends(get_db),
):
    """Schedule an email for later sending."""
    try:
        print(
            f"[Outreach] SCHEDULE requested for company='{request.company_name}', "
            f"contact='{request.contact_name}', scheduled_at='{request.scheduled_at}'"
        )
        lead_id = request.lead_id if request.lead_id and request.lead_id > 0 else None
        outreach_email = OutreachEmailModel(
            lead_id=lead_id,
            subject=request.subject,
            body=request.body,
            scheduled_at=request.scheduled_at,
            status="scheduled",
        )
        db.add(outreach_email)
        db.commit()
        return OutreachActionResponse(
            status="scheduled",
            message="Email scheduled successfully.",
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
