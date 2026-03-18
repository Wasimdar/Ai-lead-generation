"""
Email validation via ValidKit API.

Validates decision-maker emails so we can set email_confidence to "verified"
only when ValidKit reports valid + low risk. On API errors or missing key,
we keep existing confidence (inferred/pattern-based) and do not block the flow.
"""

import re
import httpx

from app.config import settings

VERIFY_PATH = "/api/v1/verify"

# Basic format check to avoid calling API for obviously invalid strings
EMAIL_RE = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")


def is_valid_email_format(email: str) -> bool:
    """Return True if string looks like an email (no API call)."""
    return bool(email and EMAIL_RE.match((email or "").strip()))


def validate_email(email: str) -> dict:
    """
    Validate a single email with ValidKit.

    Returns:
        {
            "valid": bool,   # True only when result.valid and result.risk == "low"
            "risk": str | None,  # "low" | "medium" | "high" when API succeeded
            "error": str | None,  # Set on API/network error (valid is False)
        }
    """
    email = (email or "").strip()
    out = {"valid": False, "risk": None, "error": None}

    if not email or not is_valid_email_format(email):
        out["error"] = "invalid_format"
        return out

    api_key = getattr(settings, "validkit_api_key", None)
    if not api_key or not str(api_key).strip():
        # No key configured: do not call API; treat as unverified
        return out

    try:
        with httpx.Client(timeout=10.0) as client:
            base = (settings.validkit_base_url or "").rstrip("/")
            r = client.post(
                f"{base}{VERIFY_PATH}",
                headers={
                    "X-API-Key": api_key.strip(),
                    "Content-Type": "application/json",
                },
                json={"email": email},
            )
    except Exception as e:
        out["error"] = str(e)
        return out

    if r.status_code != 200:
        out["error"] = f"http_{r.status_code}"
        try:
            body = r.json()
            if isinstance(body, dict) and "error" in body:
                out["error"] = body["error"].get("code", out["error"])
        except Exception:
            pass
        return out

    try:
        data = r.json()
    except Exception as e:
        out["error"] = str(e)
        return out

    if not data.get("success"):
        out["error"] = (data.get("error") or {}).get("code", "api_error")
        return out

    result = data.get("result") or {}
    risk = result.get("risk") or "high"
    out["risk"] = risk
    out["valid"] = bool(result.get("valid")) and (risk == "low")
    return out
