"""Follow-up, sentiment, CRM export, and nurture sequence endpoints."""
import json as _json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.schemas import (
    OutreachActionRequest,
    OutreachActionResponse,
    ReplySentimentRequest,
    ReplySentimentResponse,
    CRMExportRequest,
    CRMExportResponse,
)
from app.services.ollama_service import query_ollama
from app.services.crm_service import get_crm_client_from_settings
from app.services.linkedin_service import linkedin_service
from app.services.outreach_service import (
    build_crm_export_data,
    crm_data_to_csv,
)
from app.services.settings_service import settings_service
from app.utils.database import get_db

router = APIRouter()


@router.post("/follow-up-strategy", response_model=OutreachActionResponse)
async def follow_up_strategy_endpoint(request: OutreachActionRequest):
    """AI-generated personalized follow-up strategy using LLM."""
    try:
        prompt = f"""You are a senior B2B sales strategist specialising in AI consulting and automation services.

Generate a **personalized follow-up strategy** for this outreach situation:
- Company: {request.company_name}
- Contact: {request.contact_name}
- Subject of initial email: {request.subject}
- Email body summary: {request.body[:800] if request.body else "Not provided"}
- Preferred schedule hint: {request.scheduled_at or "not specified"}

Return a concise follow-up plan in 3–5 sentences that covers:
1. When to send the first follow-up (specific timing)
2. What angle or value to lead with in the follow-up (different from the initial email)
3. A final "break-up" email strategy if no response

Be specific to this company and contact — do NOT give generic advice.
Return only the follow-up strategy text, no labels or JSON.
"""
        strategy = query_ollama(prompt, max_tokens=250).strip()
        if not strategy:
            raise ValueError("Empty LLM response")
        return OutreachActionResponse(status="ready", message=strategy)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Follow-up strategy generation failed: {str(e)}")


@router.post("/reply-sentiment", response_model=ReplySentimentResponse)
async def reply_sentiment_endpoint(request: ReplySentimentRequest):
    """LLM-based sentiment analysis for prospect replies."""
    try:
        prompt = f"""You are an expert B2B sales analyst. Analyze the sentiment of this prospect reply to a cold outreach email.

Reply text:
\"\"\"{request.reply_text}\"\"\"

Classify the sentiment as exactly one of: Positive, Neutral, or Negative.

- Positive: The prospect shows interest, willingness to engage, or requests more information.
- Negative: The prospect explicitly declines, asks to be removed, or expresses displeasure.
- Neutral: The prospect is non-committal, asks to follow up later, or gives an ambiguous response.

Return ONLY valid JSON in this exact shape:
{{
  "sentiment": "Positive" | "Neutral" | "Negative",
  "confidence": number between 50 and 99,
  "rationale": "1-2 sentence explanation grounded in specific words or phrases from the reply"
}}

No surrounding text or markdown. Only the JSON object.
"""
        raw = query_ollama(prompt, max_tokens=200).strip()

        # Parse JSON from LLM response
        if raw.startswith("```"):
            parts = raw.split("```")
            raw = parts[1].strip() if len(parts) >= 2 else raw
        data = _json.loads(raw)

        sentiment = data.get("sentiment", "Neutral")
        if sentiment not in ("Positive", "Neutral", "Negative"):
            sentiment = "Neutral"

        return ReplySentimentResponse(
            sentiment=sentiment,
            confidence=int(min(99, max(50, data.get("confidence", 70)))),
            rationale=data.get("rationale", "Sentiment assessed from reply content."),
        )
    except _json.JSONDecodeError:
        raise HTTPException(status_code=500, detail="Sentiment LLM returned invalid JSON. Please try again.")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Sentiment analysis failed: {str(e)}")


@router.post("/export-crm", response_model=CRMExportResponse)
async def export_crm_endpoint(request: CRMExportRequest, db: Session = Depends(get_db)):
    """Export lead data to CRM. Uses user_settings for connection. When not connected, saves locally."""
    try:
        user_settings = settings_service.get_settings(db)

        linkedin_data = None
        if request.contact_name and request.contact_name.lower() not in ["there", "decision maker", "contact"]:
            linkedin_data = linkedin_service.enrich_contact_with_linkedin(
                contact_name=request.contact_name,
                company_name=request.company_name,
            )

        crm_data = build_crm_export_data(
            company_name=request.company_name,
            contact_name=request.contact_name,
            contact_email=request.contact_email,
            industry=request.industry,
            mql_score=request.mql_score,
            qualification_tag=request.qualification_tag,
            outreach_angle=request.outreach_angle,
            linkedin_url=linkedin_data.get("linkedin_url") if linkedin_data else None,
            contact_role=linkedin_data.get("role") if linkedin_data else None,
            geography=request.geography,
            phone=request.phone,
            website=request.website,
            city=request.city,
        )

        csv_content = crm_data_to_csv(crm_data)
        linkedin_enriched = linkedin_data is not None

        print(
            f"[Outreach] CRM export: company='{request.company_name}', "
            f"contact='{request.contact_name}', score={request.mql_score}, tag='{request.qualification_tag}'"
        )
        if linkedin_data:
            print(f"[Outreach] LinkedIn enrichment: {linkedin_data.get('linkedin_url')}")

        crm_client = get_crm_client_from_settings(user_settings)
        result = crm_client.upsert_contact(crm_data)

        if result.is_connected and result.success:
            platform_name = (result.platform or "CRM").capitalize()
            return CRMExportResponse(
                status="exported",
                message=f"Lead exported to {platform_name} successfully. LinkedIn enriched: {linkedin_enriched}",
                exported_fields=list(crm_data.keys()),
                crm_connected=True,
                crm_platform=result.platform,
            )
        if result.is_connected and not result.success:
            raise HTTPException(
                status_code=502,
                detail=result.error or "CRM export failed",
            )
        # Not connected: saved locally only
        return CRMExportResponse(
            status="saved_locally",
            message=f"CRM not connected. Lead saved locally (CSV, {len(csv_content)} bytes). Connect a CRM in Settings to sync. LinkedIn enriched: {linkedin_enriched}",
            exported_fields=list(crm_data.keys()),
            crm_connected=False,
            crm_platform=None,
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/nurture-sequence")
async def nurture_sequence_endpoint(request: OutreachActionRequest):
    """Generate a lead-nurturing email sequence (3–5 touchpoints)."""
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
        if raw.startswith("```"):
            parts = raw.split("```")
            if len(parts) >= 2:
                raw = parts[1]
        data = _json.loads(raw)
        return data
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Nurture sequence generation failed: {str(e)}",
        )
