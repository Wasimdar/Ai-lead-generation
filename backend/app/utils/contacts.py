"""
Contact validation utilities shared across routers and agents.
"""
import re


def is_placeholder_contact(name: str, email: str) -> bool:
    """Return True if the contact appears to be a placeholder (John Doe, test, etc.)."""
    name_l = (name or "").strip().lower()
    email_l = (email or "").strip().lower()
    placeholder_names = {
        "john doe",
        "jane doe",
        "primary decision maker",
        "contact person",
        "sample name",
    }
    if name_l in placeholder_names:
        return True
    if "john.doe@" in email_l or "jane.doe@" in email_l:
        return True
    if re.search(r"\b(doe|test|sample)\b", name_l):
        return True
    return False
