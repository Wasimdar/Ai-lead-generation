from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from typing import List
import re
import json
import csv
from io import StringIO
from app.schemas import (
    OutreachRequest,
    EmailDraft,
    OutreachActionRequest,
    OutreachActionResponse,
    ReplySentimentRequest,
    ReplySentimentResponse,
    CRMExportRequest,
    CRMExportResponse,
    CompanyFitRequest,
    CompanyFitResponse,
    DecisionMakerAnalysisRequest,
    DecisionMakerAnalysisResponse,
)
from app.services.outreach_agent import (
    generate_outreach,
    analyze_company_fit,
    analyze_decision_makers,
)
from app.services.ollama_service import query_ollama
from app.services.email_service import get_email_sender
from app.services.crm_service import get_crm_client
from app.services.linkedin_service import linkedin_service
from app.utils.database import get_db
from app.models.company_data import CompanyData
from app.models.leads import OutreachEmail as OutreachEmailModel

router = APIRouter()


def _build_contact_block_from_docs(docs: List[CompanyData]) -> tuple[str, str]:
    """
    Derive a contact signature block from our crawled company data instead of
    hard-coding it. This keeps outreach emails in sync with the latest website.
    """
    if not docs:
        return "", ""

    primary = docs[0]
    name = primary.company_name or "Our Team"
    website = primary.company_url or ""
    content = (primary.content or "")[:5000]

    email_match = re.search(
        r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", content
    )
    phone_match = re.search(
        r"\+?\d[\d\s\-]{7,}\d", content
    )

    lines: List[str] = [name]
    if email_match:
        lines.append(f"Email: {email_match.group(0)}")
    if phone_match:
        lines.append(f"Phone: {phone_match.group(0).strip()}")
    if website:
        lines.append(f"Website: {website}")

    return "\n".join(lines), name

@router.post("/generate", response_model=EmailDraft)
async def generate_email_endpoint(
    request: OutreachRequest,
    db: Session = Depends(get_db),
):
    """
    Generate a personalized outreach email.

    This endpoint will:
    - Pull our own crawled company data (from the Company Crawler)
    - Run a company-fit analysis for this specific lead
    - Feed that analysis + website context into the email generator
    """
    try:
        company_fit: CompanyFitResponse | None = None
        our_company_context: str | None = None
        contact_block: str | None = None
        our_company_name: str | None = None

        # Try to build our own company context from crawled data
        docs: List[CompanyData] = (
            db.query(CompanyData)
            .filter(CompanyData.crawl_status == "completed")
            .order_by(CompanyData.crawled_at.desc())
            .limit(3)
            .all()
        )

        if docs:
            snippets: List[str] = []
            for d in docs:
                source_label = d.company_name or d.company_url
                content = (d.content or "")[:2500]
                snippets.append(
                    f"Source: {source_label}\n"
                    f"Title: {d.title or ''}\n"
                    f"Content snippet:\n{content}\n"
                )
            our_company_context = "\n\n---\n\n".join(snippets)
            contact_block, our_company_name = _build_contact_block_from_docs(docs)

            # Build a fit request based on the outreach payload
            fit_request = CompanyFitRequest(
                lead_company_name=request.company_name,
                lead_industry=request.industry,
                lead_description=request.company_context or "",
                lead_outreach_angle=request.outreach_angle,
            )

            try:
                company_fit = await analyze_company_fit(fit_request, our_company_context)
            except Exception as e:
                # Log and fall back to generic email if fit analysis fails
                print(f"[Outreach] Company-fit analysis failed inside /generate: {e}")
                company_fit = None

        email = await generate_outreach(
            request,
            company_fit=company_fit,
            our_company_context=our_company_context,
            contact_block=contact_block,
            our_company_name=our_company_name,
            db=db,  # Pass database session for RAG to access real company data
        )
        return email
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/send", response_model=OutreachActionResponse)
async def send_email_endpoint(
    request: OutreachActionRequest,
    db: Session = Depends(get_db),
):
    """
    Approve & send action endpoint.
    For now this records action via logs and returns success response.
    """
    try:
        print(
            f"[Outreach] SEND requested for company='{request.company_name}', "
            f"contact='{request.contact_name}', subject='{request.subject[:80]}', "
            f"email='{request.contact_email or 'n/a'}'"
        )
        # Persist a record of the "sent" email for auditing and reporting.
        lead_id = request.lead_id if request.lead_id and request.lead_id > 0 else None
        outreach_email = OutreachEmailModel(
            lead_id=lead_id,
            subject=request.subject,
            body=request.body,
            status="sent",
        )
        db.add(outreach_email)
        db.commit()

        # Optionally send a real email if email sending is configured.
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
    """
    Schedule action endpoint.
    For now this records action via logs and returns success response.
    """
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


@router.post("/follow-up-strategy", response_model=OutreachActionResponse)
async def follow_up_strategy_endpoint(request: OutreachActionRequest):
    """
    Generate a simple follow-up strategy recommendation.
    """
    try:
        schedule_hint = request.scheduled_at or "within 3 business days"
        return OutreachActionResponse(
            status="ready",
            message=(
                f"Follow-up plan: send first follow-up {schedule_hint}, "
                "share one industry use-case metric, then send a final value-check email after 5 business days."
            ),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/reply-sentiment", response_model=ReplySentimentResponse)
async def reply_sentiment_endpoint(request: ReplySentimentRequest):
    """
    Lightweight sentiment heuristic for inbound replies.
    """
    try:
        text = request.reply_text.lower()
        positive_tokens = ["interested", "yes", "sounds good", "let's talk", "demo", "meeting"]
        negative_tokens = ["not interested", "stop", "unsubscribe", "no thanks", "remove"]
        neutral_tokens = ["later", "next quarter", "busy", "follow up"]

        pos = sum(1 for t in positive_tokens if t in text)
        neg = sum(1 for t in negative_tokens if t in text)
        neu = sum(1 for t in neutral_tokens if t in text)

        if neg > pos and neg >= neu:
            sentiment = "Negative"
            confidence = min(95, 60 + neg * 12)
            rationale = "Reply contains explicit decline signals."
        elif pos > neg:
            sentiment = "Positive"
            confidence = min(95, 60 + pos * 10)
            rationale = "Reply indicates intent to continue the conversation."
        else:
            sentiment = "Neutral"
            confidence = 62 + min(20, neu * 5)
            rationale = "Reply suggests delayed or ambiguous intent."

        return ReplySentimentResponse(
            sentiment=sentiment,
            confidence=confidence,
            rationale=rationale,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/export-crm", response_model=CRMExportResponse)
async def export_crm_endpoint(request: CRMExportRequest):
    """
    Export lead data to CRM format (JSON/CSV-ready structure).
    Includes LinkedIn enrichment if available.
    """
    try:
        # Enrich with LinkedIn if contact name provided
        linkedin_data = None
        if request.contact_name and request.contact_name.lower() not in ["there", "decision maker", "contact"]:
            linkedin_data = linkedin_service.enrich_contact_with_linkedin(
                contact_name=request.contact_name,
                company_name=request.company_name,
            )
        
        # Build CRM-ready data structure
        crm_data = {
            "company_name": request.company_name,
            "contact_name": request.contact_name,
            "contact_email": request.contact_email,
            "industry": request.industry,
            "mql_score": request.mql_score,
            "qualification_tag": request.qualification_tag,
            "outreach_angle": request.outreach_angle,
            "linkedin_url": linkedin_data.get("linkedin_url") if linkedin_data else None,
            "contact_role": linkedin_data.get("role") if linkedin_data else None,
            "exported_at": json.dumps({"timestamp": str(__import__("datetime").datetime.utcnow())}),
        }
        
        # Generate CSV-ready format
        csv_buffer = StringIO()
        writer = csv.DictWriter(csv_buffer, fieldnames=crm_data.keys())
        writer.writeheader()
        writer.writerow(crm_data)
        csv_content = csv_buffer.getvalue()
        
        print(
            f"[Outreach] CRM export: company='{request.company_name}', "
            f"contact='{request.contact_name}', score={request.mql_score}, tag='{request.qualification_tag}'"
        )
        if linkedin_data:
            print(f"[Outreach] LinkedIn enrichment: {linkedin_data.get('linkedin_url')}")
        
        exported_fields = list(crm_data.keys())

        # Optionally push to a live CRM if configured.
        crm_client = get_crm_client()
        crm_client.upsert_contact(crm_data)

        return CRMExportResponse(
            status="exported",
            message=f"Lead exported to CRM successfully. CSV format: {len(csv_content)} bytes. LinkedIn enriched: {linkedin_data is not None}",
            exported_fields=exported_fields,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/nurture-sequence")
async def nurture_sequence_endpoint(request: OutreachActionRequest):
    """
    Generate a simple lead-nurturing email sequence (top-of-funnel automation).

    Uses the same context as outreach (company + contact + subject/body) and returns
    3–5 touchpoints with timing and CTA suggestions.
    """
    prompt = f"""
You are a senior B2B sales strategist specialising in AI consulting services.

Design a short **email nurturing sequence** (3–5 touches) for this lead:
- Company: {request.company_name}
- Contact: {request.contact_name}
- Initial subject: {request.subject}
- Initial email body:
\"\"\"{request.body[:2500]}\"\"\"

Return ONLY valid JSON in this shape:
{{
  "sequence": [
    {{
      "step": 1,
      "day_offset": 0,
      "purpose": "Initial outreach",
      "summary": "What this email is trying to achieve in 1–2 sentences",
      "suggested_cta": "Short CTA line for this step"
    }},
    {{
      "step": 2,
      "day_offset": 3,
      "purpose": "Follow-up with new angle",
      "summary": "...",
      "suggested_cta": "..."
    }}
  ]
}}
Do not include any explanation or markdown, just the JSON object.
"""
    try:
        raw = query_ollama(prompt, max_tokens=600).strip()
        # Basic fence stripping if model wraps JSON
        if raw.startswith("```"):
            parts = raw.split("```")
            if len(parts) >= 2:
                raw = parts[1]
        import json as _json

        data = _json.loads(raw)
        return data
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Nurture sequence generation failed: {str(e)}",
        )

@router.post("/company-fit", response_model=CompanyFitResponse)
async def company_fit_endpoint(
    request: CompanyFitRequest,
    db: Session = Depends(get_db),
):
    """
    Analyze how our company (based on crawled website data) can help a specific lead.

    This endpoint:
    - Pulls the most recent crawled company website content from the vector database
    - Feeds it into the AI model alongside the lead's profile
    - Returns a structured fit analysis and pitch outline
    """
    try:
        # Get most recent crawled company data entries (assumed to be our own properties)
        docs: List[CompanyData] = (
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

        # Build rich context from crawled pages
        snippets: List[str] = []
        for d in docs:
            source_label = d.company_name or d.company_url
            content = (d.content or "")[:3000]
            snippets.append(
                f"Source: {source_label}\n"
                f"Title: {d.title or ''}\n"
                f"Content snippet:\n{content}\n"
            )

        company_context = "\n\n---\n\n".join(snippets)

        return await analyze_company_fit(request, company_context)

    except HTTPException:
        # Re-raise explicit HTTP errors
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Company-fit analysis failed: {str(e)}")


@router.post(
    "/decision-makers",
    response_model=DecisionMakerAnalysisResponse,
)
async def decision_maker_analysis_endpoint(
    request: DecisionMakerAnalysisRequest,
    db: Session = Depends(get_db),
):
    """
    Dedicated endpoint for **role-level Decision-Maker Identification**.

    This keeps decision-maker reasoning separate from broader business-fit analysis and
    returns:
    - Which senior roles to approach
    - Why those roles are relevant for this opportunity
    - Any key assumptions
    """
    try:
        docs: List[CompanyData] = (
            db.query(CompanyData)
            .filter(CompanyData.crawl_status == "completed")
            .order_by(CompanyData.crawled_at.desc())
            .limit(3)
            .all()
        )

        our_company_context = ""
        if docs:
            snippets: List[str] = []
            for d in docs:
                source_label = d.company_name or d.company_url
                content = (d.content or "")[:2500]
                snippets.append(
                    f"Source: {source_label}\n"
                    f"Title: {d.title or ''}\n"
                    f"Content snippet:\n{content}\n"
                )
            our_company_context = "\n\n---\n\n".join(snippets)

        return await analyze_decision_makers(request, our_company_context)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Decision-maker analysis failed: {str(e)}",
        )