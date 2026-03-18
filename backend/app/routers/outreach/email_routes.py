"""Email generation, send, schedule, and engagement-tracking endpoints."""
import secrets
from datetime import datetime

from fastapi import APIRouter, HTTPException, Depends, Response
from fastapi.responses import RedirectResponse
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
from app.config import settings
from app.services.crm_service import get_crm_client_from_settings
from app.services.outreach_service import build_crm_export_data
from app.services.settings_service import settings_service
from app.utils.database import get_db
from app.models.company_data import CompanyData
from app.models.leads import OutreachEmail as OutreachEmailModel, CompanyIntelligence, Company as CompanyModel

router = APIRouter()


def _inject_tracking(body: str, token: str, base_url: str) -> str:
    """Append a 1x1 tracking pixel and wrap plain-text URLs with tracked redirects."""
    tracking_pixel = f'\n\n<img src="{base_url}/api/outreach/track/{token}" width="1" height="1" style="display:none" />'
    return body + tracking_pixel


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
    """Approve & send — records to DB with tracking token; optionally sends via email service."""
    try:
        print(
            f"[Outreach] SEND requested for company='{request.company_name}', "
            f"contact='{request.contact_name}', subject='{request.subject[:80]}', "
            f"email='{request.contact_email or 'n/a'}'"
        )
        lead_id = request.lead_id if request.lead_id and request.lead_id > 0 else None

        # Generate a unique tracking token for open-tracking
        tracking_token = secrets.token_urlsafe(24)
        body_with_tracking = _inject_tracking(
            request.body, tracking_token,
            base_url=settings.api_base_url.rstrip("/"),
        )

        outreach_email = OutreachEmailModel(
            lead_id=lead_id,
            company_name=request.company_name,
            contact_email=request.contact_email,
            subject=request.subject,
            body=request.body,
            status="sent",
            tracking_token=tracking_token,
        )
        db.add(outreach_email)
        db.commit()
        db.refresh(outreach_email)

        if request.contact_email:
            sender = get_email_sender()
            sender.send(request.contact_email, request.subject, body_with_tracking)

        # Auto-export to CRM if connected
        _auto_crm_export(db, request)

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
        tracking_token = secrets.token_urlsafe(24)
        outreach_email = OutreachEmailModel(
            lead_id=lead_id,
            company_name=request.company_name,
            contact_email=request.contact_email,
            subject=request.subject,
            body=request.body,
            scheduled_at=request.scheduled_at,
            status="scheduled",
            tracking_token=tracking_token,
        )
        db.add(outreach_email)
        db.commit()
        return OutreachActionResponse(
            status="scheduled",
            message="Email scheduled successfully.",
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/track/{token}")
async def track_email_open(token: str, db: Session = Depends(get_db)):
    """
    Email open-tracking endpoint.
    Called when the 1×1 tracking pixel in a sent email is loaded.
    Updates OutreachEmail status to 'opened' and records opened_at timestamp.
    Also updates the lead's CompanyIntelligence engagement level for MQL scoring.
    """
    try:
        email_record = (
            db.query(OutreachEmailModel)
            .filter(OutreachEmailModel.tracking_token == token)
            .first()
        )
        if email_record and email_record.status == "sent":
            email_record.status = "opened"
            email_record.opened_at = datetime.utcnow()
            db.commit()

            # Update lead engagement level in CompanyIntelligence
            if email_record.lead_id:
                intel = (
                    db.query(CompanyIntelligence)
                    .filter(CompanyIntelligence.company_id == email_record.lead_id)
                    .first()
                )
                if intel and intel.status not in ("Responded",):
                    intel.status = "Contacted"
                    db.commit()

            print(f"[Tracking] Email opened: token={token}, email_id={email_record.id if email_record else 'unknown'}")
    except Exception as e:
        print(f"[Tracking] Failed to record email open for token={token}: {e}")

    # Return a 1x1 transparent GIF regardless of outcome
    pixel = (
        b"\x47\x49\x46\x38\x39\x61\x01\x00\x01\x00\x80\x00\x00"
        b"\xff\xff\xff\x00\x00\x00\x21\xf9\x04\x00\x00\x00\x00\x00"
        b"\x2c\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02\x44\x01\x00\x3b"
    )
    return Response(content=pixel, media_type="image/gif")


@router.get("/engagement/{email_id}")
async def get_email_engagement(email_id: int, db: Session = Depends(get_db)):
    """Return engagement stats for a sent email."""
    email_record = (
        db.query(OutreachEmailModel)
        .filter(OutreachEmailModel.id == email_id)
        .first()
    )
    if not email_record:
        raise HTTPException(status_code=404, detail="Email not found")
    return {
        "id": email_record.id,
        "status": email_record.status,
        "opened_at": email_record.opened_at.isoformat() if email_record.opened_at else None,
        "click_count": email_record.click_count or 0,
        "contact_email": email_record.contact_email,
        "company_name": email_record.company_name,
        "engagement_level": _status_to_engagement(email_record.status),
    }


def _status_to_engagement(status: str) -> str:
    mapping = {
        "replied": "High",
        "opened": "Medium",
        "sent": "Low",
        "scheduled": "None",
        "draft": "None",
    }
    return mapping.get(status, "Unknown")


def _auto_crm_export(db: Session, request: OutreachActionRequest) -> None:
    """Automatically export to CRM when an email is sent, if CRM is connected."""
    try:
        user_settings = settings_service.get_settings(db)
        crm_client = get_crm_client_from_settings(user_settings)
        if not crm_client:
            return
        crm_data = build_crm_export_data(
            company_name=request.company_name,
            contact_name=request.contact_name,
            contact_email=request.contact_email,
            industry="General",
            mql_score=70,
            qualification_tag="Warm Lead",
            outreach_angle=None,
        )
        result = crm_client.upsert_contact(crm_data)
        if result.is_connected and result.success:
            print(f"[AutoCRM] Auto-exported to CRM on send: company='{request.company_name}'")
        elif result.is_connected and not result.success:
            print(f"[AutoCRM] CRM export failed on send: {result.error}")
    except Exception as e:
        print(f"[AutoCRM] Auto-CRM export silently failed on send: {e}")
