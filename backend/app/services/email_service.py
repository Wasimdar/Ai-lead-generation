"""
Email sending abstraction.

Default behaviour logs emails only (safe for dev). When EMAIL_SENDER_MODE=smtp
and SMTP_... settings are configured, it will send real emails via SMTP.
"""

from __future__ import annotations

import smtplib
from email.message import EmailMessage
from typing import Protocol

from app.config import settings


class EmailSender(Protocol):
    def send(self, to: str, subject: str, body: str) -> None: ...


class LogEmailSender:
    """Safe no-op sender used by default."""

    def send(self, to: str, subject: str, body: str) -> None:
        print(f"[EmailSender] LOG to={to!r} subject={subject!r} body_len={len(body)}")


class SMTPEmailSender:
    """Simple SMTP sender (e.g. Gmail, transactional provider)."""

    def __init__(self) -> None:
        self.host = settings.smtp_host
        self.port = int(getattr(settings, "smtp_port", 465) or 465)
        self.user = settings.smtp_user
        self.password = settings.smtp_password

    def send(self, to: str, subject: str, body: str) -> None:
        if not (self.host and self.user and self.password):
            print("[EmailSender] SMTP not fully configured; falling back to log")
            LogEmailSender().send(to, subject, body)
            return

        msg = EmailMessage()
        msg["From"] = self.user
        msg["To"] = to
        msg["Subject"] = subject
        msg.set_content(body)

        try:
            with smtplib.SMTP_SSL(self.host, self.port) as s:
                s.login(self.user, self.password)
                s.send_message(msg)
            print(f"[EmailSender] SMTP sent to={to!r} subject={subject!r}")
        except Exception as e:
            print(f"[EmailSender] SMTP send failed for {to}: {e}")


def get_email_sender() -> EmailSender:
    mode = (getattr(settings, "email_sender_mode", "") or "").lower()
    if mode == "smtp":
        return SMTPEmailSender()
    return LogEmailSender()

