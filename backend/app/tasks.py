from __future__ import annotations

from datetime import datetime, timezone

from app.celery_app import celery_app
from app.utils.database import SessionLocal
from app.services.email_service import get_email_sender
from backend.app.models.leads import OutreachEmail


@celery_app.task
def send_scheduled_emails() -> None:
    """
    Celery task that sends any due scheduled outreach emails.

    Run periodically, e.g. every 5 minutes:
      celery -A app.celery_app.celery_app beat
      celery -A app.celery_app.celery_app worker -l info
    """
    db = SessionLocal()
    sender = get_email_sender()
    now = datetime.now(timezone.utc)
    try:
        pending = (
            db.query(OutreachEmail)
            .filter(
                OutreachEmail.status == "scheduled",
                OutreachEmail.scheduled_at != None,  # noqa: E711
                OutreachEmail.scheduled_at <= now,
            )
            .all()
        )
        print(f"[Tasks] Found {len(pending)} scheduled emails to send")
        for email in pending:
            # In this project we don't yet store recipient email on OutreachEmail.
            # You can extend the model later; for now we just log body/subject.
            recipient = "unknown@example.com"
            sender.send(recipient, email.subject, email.body)
            email.status = "sent"
            email.sent_at = now
        db.commit()
    except Exception as e:
        print(f"[Tasks] send_scheduled_emails failed: {e}")
        db.rollback()
    finally:
        db.close()

