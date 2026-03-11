"""
Feedback service: stores human-in-the-loop validation events and
lets discovery adjust scores based on historical outcomes.
"""

from __future__ import annotations

from typing import Literal
from sqlalchemy.orm import Session
import json

from app.models.leads import Company, CompanyIntelligence, LeadFeedback


FeedbackEventType = Literal["validated", "rejected", "edited"]


def record_feedback(
    db: Session,
    company: Company,
    intel: CompanyIntelligence,
    event_type: FeedbackEventType,
) -> None:
    """
    Persist a compact snapshot of a human feedback event.

    We intentionally keep this simple: a JSON blob with the most important fields.
    Later this can be turned into embeddings / pgvector rows without changing callers.
    """
    try:
        snapshot = {
            "event_type": event_type,
            "company_id": company.id,
            "company_name": company.name,
            "industry": company.industry,
            "geography": company.geography,
            "size": company.size,
            "status": intel.status,
            "priority": intel.priority,
            "mql_score": float(intel.mql_score or 0.0),
            "mql_tag": intel.mql_tag,
            "outreach_angle": intel.outreach_angle,
        }
        # Upsert-style behaviour: keep only the latest feedback row per company.
        existing = (
            db.query(LeadFeedback)
            .filter(LeadFeedback.company_id == company.id)
            .order_by(LeadFeedback.created_at.desc())
            .first()
        )
        if existing:
            existing.event_type = event_type
            existing.context = json.dumps(snapshot)
        else:
            fb = LeadFeedback(
                company_id=company.id,
                event_type=event_type,
                context=json.dumps(snapshot),
            )
            db.add(fb)
        db.commit()
    except Exception as e:
        # Feedback logging must never break the main request.
        print(f"[FeedbackService] Failed to record feedback for company_id={company.id}: {e}")


def feedback_bias_for_segment(
    db: Session,
    industry: str,
    size: str,
) -> float:
    """
    Very lightweight "learning" from feedback:

    - Looks at all feedback events for companies in the same industry + size bucket.
    - If many validated vs rejected, returns a positive bias.
    - If many rejected vs validated, returns a negative bias.

    The bias is later applied as a small adjustment to the MQL score during discovery.
    """
    try:
        # Join feedback -> company to get segment.
        q = (
            db.query(LeadFeedback, Company)
            .join(Company, Company.id == LeadFeedback.company_id)
            .filter(Company.industry == industry, Company.size == size)
        )
        validated = 0
        rejected = 0
        for fb, _comp in q:
            if fb.event_type == "validated":
                validated += 1
            elif fb.event_type == "rejected":
                rejected += 1

        total = validated + rejected
        if total == 0:
            return 0.0

        # Normalized difference in [-1, 1]
        score = (validated - rejected) / float(total)
        # Map to a modest MQL adjustment range [-12, +12]
        return max(-12.0, min(12.0, score * 12.0))
    except Exception as e:
        print(f"[FeedbackService] Failed to compute bias for segment {industry}/{size}: {e}")
        return 0.0

