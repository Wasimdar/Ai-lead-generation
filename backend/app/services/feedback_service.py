"""
Feedback service: stores human-in-the-loop validation events and
adjusts future discovery scores based on historical outcomes.

Enhanced learning strategy:
- Tracks which signal types were present when leads were validated vs rejected
- Builds a preference profile per industry+size segment
- Applies weighted score adjustments to new discoveries
- Returns preferred signal types so the discovery agent can bias results
"""

from __future__ import annotations

import json
from collections import Counter
from typing import Literal, List, Dict, Any

from sqlalchemy.orm import Session

from app.models.leads import Company, CompanyIntelligence, LeadFeedback


FeedbackEventType = Literal["validated", "rejected", "edited"]

# Maximum positive/negative MQL bias applied from feedback
_MAX_BIAS = 20.0


def record_feedback(
    db: Session,
    company: Company,
    intel: CompanyIntelligence,
    event_type: FeedbackEventType,
) -> None:
    """
    Persist a compact snapshot of a human feedback event including signal types
    for weighted learning.
    """
    try:
        # Extract signal types from the stored JSON
        signals_raw = []
        if intel.signals_json:
            try:
                signals_raw = json.loads(intel.signals_json) or []
            except Exception:
                pass
        signal_types = [s.get("type", "") for s in signals_raw if s.get("type")]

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
            "signal_types": signal_types,
        }

        existing = (
            db.query(LeadFeedback)
            .filter(LeadFeedback.company_id == company.id)
            .order_by(LeadFeedback.created_at.desc())
            .first()
        )
        if existing:
            existing.event_type = event_type
            existing.context = json.dumps(snapshot)
            existing.signal_types_json = json.dumps(signal_types)
            existing.priority = intel.priority
            existing.mql_score = float(intel.mql_score or 0.0)
        else:
            fb = LeadFeedback(
                company_id=company.id,
                event_type=event_type,
                context=json.dumps(snapshot),
                signal_types_json=json.dumps(signal_types),
                priority=intel.priority,
                mql_score=float(intel.mql_score or 0.0),
            )
            db.add(fb)
        db.commit()
    except Exception as e:
        print(f"[FeedbackService] Failed to record feedback for company_id={company.id}: {e}")


def feedback_bias_for_segment(
    db: Session,
    industry: str,
    size: str,
) -> float:
    """
    Weighted MQL score bias derived from historical human feedback.

    Algorithm:
    1. Fetch all feedback events for the same industry + size bucket.
    2. Count validated vs rejected events.
    3. Weight by MQL score confidence: higher-scored leads carry more weight.
    4. Compute a bias in [-MAX_BIAS, +MAX_BIAS].
    """
    try:
        q = (
            db.query(LeadFeedback, Company)
            .join(Company, Company.id == LeadFeedback.company_id)
            .filter(Company.industry == industry, Company.size == size)
            .all()
        )

        validated_weight = 0.0
        rejected_weight = 0.0

        for fb, _comp in q:
            # Use stored MQL score as confidence weight (default 50 if missing)
            weight = max(1.0, float(fb.mql_score or 50.0)) / 100.0
            if fb.event_type == "validated":
                validated_weight += weight
            elif fb.event_type == "rejected":
                rejected_weight += weight

        total_weight = validated_weight + rejected_weight
        if total_weight == 0:
            return 0.0

        # Normalized difference in [-1, 1], mapped to [-MAX_BIAS, +MAX_BIAS]
        score = (validated_weight - rejected_weight) / total_weight
        return max(-_MAX_BIAS, min(_MAX_BIAS, score * _MAX_BIAS))
    except Exception as e:
        print(f"[FeedbackService] Failed to compute bias for segment {industry}/{size}: {e}")
        return 0.0


def preferred_signal_types_for_segment(
    db: Session,
    industry: str,
    size: str,
) -> List[str]:
    """
    Return the signal types most associated with validated (approved) leads
    in this industry+size segment. Used to surface more relevant leads in discovery.
    """
    try:
        q = (
            db.query(LeadFeedback, Company)
            .join(Company, Company.id == LeadFeedback.company_id)
            .filter(
                Company.industry == industry,
                Company.size == size,
                LeadFeedback.event_type == "validated",
            )
            .all()
        )

        counter: Counter = Counter()
        for fb, _comp in q:
            if fb.signal_types_json:
                try:
                    types = json.loads(fb.signal_types_json) or []
                    counter.update(types)
                except Exception:
                    pass

        return [sig_type for sig_type, _ in counter.most_common(5)]
    except Exception as e:
        print(f"[FeedbackService] Failed to get preferred signals for {industry}/{size}: {e}")
        return []


def get_feedback_profile(
    db: Session,
    industry: str,
    size: str,
) -> Dict[str, Any]:
    """
    Return a comprehensive feedback learning profile for a segment.
    Used to inform discovery prompts and qualify leads more accurately.
    """
    try:
        q = (
            db.query(LeadFeedback, Company)
            .join(Company, Company.id == LeadFeedback.company_id)
            .filter(Company.industry == industry, Company.size == size)
            .all()
        )

        validated_count = 0
        rejected_count = 0
        validated_mql_scores = []
        validated_signal_types: Counter = Counter()

        for fb, _comp in q:
            if fb.event_type == "validated":
                validated_count += 1
                if fb.mql_score:
                    validated_mql_scores.append(float(fb.mql_score))
                if fb.signal_types_json:
                    try:
                        types = json.loads(fb.signal_types_json) or []
                        validated_signal_types.update(types)
                    except Exception:
                        pass
            elif fb.event_type == "rejected":
                rejected_count += 1

        avg_validated_mql = (
            sum(validated_mql_scores) / len(validated_mql_scores)
            if validated_mql_scores else 0.0
        )
        top_signals = [sig for sig, _ in validated_signal_types.most_common(5)]

        return {
            "industry": industry,
            "size": size,
            "validated_count": validated_count,
            "rejected_count": rejected_count,
            "avg_validated_mql_score": round(avg_validated_mql, 1),
            "preferred_signal_types": top_signals,
            "has_feedback": (validated_count + rejected_count) > 0,
        }
    except Exception as e:
        print(f"[FeedbackService] Failed to get profile for {industry}/{size}: {e}")
        return {
            "industry": industry, "size": size,
            "validated_count": 0, "rejected_count": 0,
            "avg_validated_mql_score": 0.0,
            "preferred_signal_types": [],
            "has_feedback": False,
        }
