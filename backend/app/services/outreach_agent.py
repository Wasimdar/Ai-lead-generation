import json
import re
from typing import Optional
from sqlalchemy.orm import Session

from app.services.ollama_service import query_ollama, ollama_service
from app.services.rag_service import rag_service
from app.schemas import (
    OutreachRequest,
    EmailDraft,
    CompanyFitRequest,
    CompanyFitResponse,
    DecisionMakerAnalysisRequest,
    DecisionMakerAnalysisResponse,
)


ROLE_WEIGHTS = {
    "cto": 28,
    "chief technology officer": 28,
    "head of data": 26,
    "chief data officer": 26,
    "coo": 24,
    "chief operating officer": 24,
    "vp": 18,
    "director": 15,
}

INDUSTRY_FIT = {
    "bfsi": 20,
    "retail": 16,
    "manufacturing": 16,
    "healthcare": 18,
    "saas": 20,
}

COMPANY_SIZE_FIT = {
    "startup": 10,
    "smb": 14,
    "mid-market": 18,
    "enterprise": 22,
}

ENGAGEMENT_FIT = {
    "none": 0,
    "low": 5,
    "medium": 10,
    "high": 16,
    "unknown": 6,
}


def _role_relevance_score(roles: list[str] | None) -> int:
    if not roles:
        return 10
    top = 0
    for role in roles:
        role_l = role.lower()
        matched = 10
        for key, score in ROLE_WEIGHTS.items():
            if key in role_l:
                matched = max(matched, score)
        top = max(top, matched)
    return min(top, 30)


def _signals_score(count: int | None) -> int:
    c = max(0, int(count or 0))
    # Saturates at 6+ buying signals
    return min(24, c * 4)


def _tag_from_score(score: int) -> str:
    if score >= 80:
        return "High-Intent Prospect"
    if score >= 50:
        return "Warm Lead"
    return "Cold Lead"


def _build_email_instructions(email_type: str) -> str:
    et = (email_type or "Standard Business").strip().lower()
    if et == "quick touch":
        return "Write a quick-touch email in 4-6 lines with one concise CTA."
    if et == "consultative":
        return (
            "Write a consultative email with analysis, indicative metrics, and clear next steps."
        )
    return "Write a standard business email with industry context and pain-point framing."


async def generate_outreach(
    request: OutreachRequest,
    company_fit: CompanyFitResponse | None = None,
    our_company_context: str | None = None,
    contact_block: str | None = None,
    our_company_name: str | None = None,
    db: Session | None = None,
) -> EmailDraft:
    """
    Use RAG + Ollama to generate a personalized outreach email.

    The email is grounded in:
    - Lead context (signals, description, outreach angle)
    - Our own company data (website / case studies) via `our_company_context`
    - A structured company-fit analysis (how we can realistically help this lead)
    """
    context = request.company_context or ""
    angle = request.outreach_angle or ""
    service_types = [s.strip() for s in (request.cta_style or "").split(",") if s.strip()]

    fit_block = ""
    if company_fit:
        points = "\n".join(f"- {p}" for p in company_fit.alignment_points)
        uses = "\n".join(f"- {u}" for u in company_fit.suggested_use_cases)
        fit_block = f"""
Company-fit analysis (how we can help this specific lead):
Fit summary:
{company_fit.fit_summary}

Key alignment points:
{points or '- (no explicit points, keep the pitch narrow and honest)'}

Suggested use cases we could deliver:
{uses or '- (not specified)'}

Suggested email opening:
{company_fit.email_opening}

Suggested body outline:
{company_fit.email_body_outline}
"""

    our_block = ""
    if our_company_context:
        our_block = f"""
Our company capabilities & proof points (from our website and case studies):
{our_company_context}
"""

    base_prompt = f"""
You are a senior AI consultant writing a cold outbound email on behalf of our AI consulting & implementation firm.

Company (prospect): {request.company_name}
Contact: {request.contact_name}
Industry: {request.industry}
Tone: {request.tone}
Length: {request.length}
Email type: {request.email_type}
CTA style: {request.cta_style}

Prospect context (public signals, description, recent moves):
{context}

AI opportunity angle (how AI can help and what gaps exist today):
{angle}

{our_block}

{fit_block}

Write a highly relevant, *non-generic* email that:
- Clearly references the prospect's situation and signals above
- Explains, in concrete terms, how OUR company can help and what gaps we fill for them
- ONLY references capabilities, services, or solutions that are ACTUALLY mentioned in "Our company capabilities & proof points" above
- DO NOT make up case studies, client names (like "NovaCare", "Meridian Financial", etc.), metrics, or results that are not explicitly in the company data
- If no specific case studies are available, focus on general capabilities and how they apply to this prospect
- Sounds credible (no buzzword soup, no fake promises) and senior (C-level friendly)
- Ends with a clear {request.cta_style.lower()} that feels natural for this context.
- Do NOT include ANY placeholder tokens like "[Your Name]", "[Your Company Name]", "[Phone Number]", "[Email Address]", "[Contact Information]", or any other bracketed placeholders.
- Do NOT add a signature block, contact information, phone numbers, or email addresses in the body - these will be added automatically.
- Write ONLY the email body content ending with "Best regards," or similar closing - nothing else.
{_build_email_instructions(request.email_type)}

Do NOT restate the JSON or bullet lists explicitly; synthesize them.
Return only the email body, no extra commentary.
"""

    # Use RAG: retrieve relevant capabilities from real company data, then generate with augmented context
    # Note: If db is not provided, RAG will return empty capabilities (graceful degradation)
    body = rag_service.generate_with_rag(
        db=db,
        base_prompt=base_prompt,
        company_context=context,
        industry=request.industry,
        service_types=service_types,
    ) if db else ollama_service.generate_text(base_prompt, max_tokens=800)
    body = (body or "").strip()

    # Some model outputs prepend a "Subject: ..." line inside the body.
    # Strip any leading subject line so it doesn't appear in the Gmail body.
    body = re.sub(r"^subject\s*[:\-]\s.*\n+", "", body, flags=re.IGNORECASE)

    # Strip common placeholder footer blocks the model might still emit and
    # ensure our real contact details are always present.
    # If model emitted placeholder company tokens, replace them with our actual company name.
    clean_our_name = (our_company_name or "").strip()
    if clean_our_name:
        body = re.sub(
            r"\[\s*Our Company Name\s*\]",
            clean_our_name,
            body,
            flags=re.IGNORECASE,
        )
        body = re.sub(
            r"\bOur Company Name\b",
            clean_our_name,
            body,
            flags=re.IGNORECASE,
        )

    placeholder_tokens = [
        "[Your Full Name]",
        "[Your Position]",
        "[Your Company Name]",
        "[Your Contact Information]",
        "[Your Name]",
        "[Phone Number]",
        "[Email Address]",
        "[Phone]",
        "[Email]",
        "[Contact Information]",
        "[Contact Details]",
        "Your Full Name",
        "Your Company Name",
        "Your Name",
        "Phone Number",
        "Email Address",
    ]

    # Remove explicit placeholder phrases (case-insensitive)
    for token in placeholder_tokens:
        body = re.sub(re.escape(token), "", body, flags=re.IGNORECASE)

    # Also remove any generic bracketed placeholder patterns (Your/Our/Phone/Email/etc.)
    body = re.sub(r"\[\s*(Your|Our|Phone|Email|Contact)\s+[^\]]*\]", "", body, flags=re.IGNORECASE)
    
    # Remove standalone placeholder lines (lines that are just placeholders)
    body = re.sub(r"^\s*\[.*?\]\s*$", "", body, flags=re.IGNORECASE | re.MULTILINE)

    # Remove any signature/contact blocks that the LLM might have generated
    # This includes lines with "Phone:", "Email:", "Website:", job titles, etc.
    # Split into lines and filter out signature-like lines
    lines = body.split('\n')
    cleaned_lines = []
    in_signature_block = False
    
    for line in lines:
        line_stripped = line.strip()
        line_lower = line_stripped.lower()
        
        # Detect start of signature block (job titles, "Director of", etc.)
        if any(title in line_lower for title in ['director of', 'manager of', 'head of', 'vp of', 'chief', 'president', 'ceo', 'cto', 'founder']):
            in_signature_block = True
            continue  # Skip job title lines
        
        # If we're in a signature block, skip contact info lines
        if in_signature_block:
            # Skip lines with contact patterns (Phone:, Email:, Website:, etc.)
            if any(pattern in line_lower for pattern in ['phone:', 'email:', 'website:', 'contact:', 'tel:', 'mobile:']):
                continue
            # Reset if we hit a blank line (end of signature block)
            if not line_stripped:
                in_signature_block = False
                continue
            # Skip other lines in signature block
            continue
        
        # Keep all other lines
        cleaned_lines.append(line)
    
    body = '\n'.join(cleaned_lines)
    
    # Also remove any standalone contact lines that might have been missed
    # (lines that are just "Phone: ..." or "Email: ..." without being in a signature block)
    body_lines = body.split('\n')
    final_lines = []
    for line in body_lines:
        line_stripped = line.strip()
        line_lower = line_stripped.lower()
        # Skip standalone contact info lines (but keep if they're part of normal text)
        if re.match(r'^\s*(Phone|Email|Website|Contact|Tel|Mobile)\s*:\s*', line_stripped, re.IGNORECASE):
            # Only skip if it's a standalone line (not part of a sentence)
            if len(line_stripped.split()) <= 5:  # Short lines are likely signature lines
                continue
        final_lines.append(line)
    
    body = '\n'.join(final_lines)
    
    # Collapse excessive blank lines that might be left behind
    body = re.sub(r"\n\s*\n\s*\n+", "\n\n", body).strip()

    # Append our real contact block, ensuring it appears ONLY once at the bottom.
    contact_block = (contact_block or "").strip()
    if contact_block:
        # 1) Remove any lines in the body that exactly match lines from the contact block
        #    (this strips any earlier signature that repeats our company name / phone / website).
        contact_lines_norm = {
            line.strip().lower()
            for line in contact_block.split("\n")
            if line.strip()
        }
        if contact_lines_norm:
            body_lines = body.split("\n")
            filtered_lines = [
                line
                for line in body_lines
                if line.strip().lower() not in contact_lines_norm
            ]
            body = "\n".join(filtered_lines).strip()

        # 2) Append the canonical contact block once at the end.
        if body:
            body = f"{body}\n\n{contact_block}"
        else:
            body = contact_block

    # Generate a dynamic subject line that matches the actual email content
    # and value proposition instead of a hard-coded template.
    subject_prompt = f"""
You are crafting a subject line for a B2B outbound email.

Prospect company: {request.company_name}
Industry: {request.industry}
CTA style: {request.cta_style}

EMAIL BODY:
\"\"\"{body[:2000]}\"\"\"

Write ONE professional, non-clickbait subject line (max 90 characters) that:
- Accurately reflects the email body and the AI / automation value we propose
- Feels tailored to this prospect (not generic)
- Would be acceptable in a real sales outreach sequence.

Return ONLY the subject text, without any prefixes like "Subject:" and without quotes.
"""
    raw_subject = query_ollama(subject_prompt, max_tokens=60).strip()
    # Clean up common model wrappers
    raw_subject = re.sub(r"^subject\s*[:\-]\s*", "", raw_subject, flags=re.IGNORECASE).strip()
    if raw_subject.startswith(("\"", "“")) and raw_subject.endswith(("\"", "”")):
        raw_subject = raw_subject[1:-1].strip()
    subject = raw_subject or f"AI solutions for {request.company_name}"
    role_score = _role_relevance_score(request.decision_maker_roles)
    industry_score = INDUSTRY_FIT.get((request.industry or "").lower(), 12)
    size_score = COMPANY_SIZE_FIT.get((request.company_size or "").lower(), 12)
    signal_score = _signals_score(request.buying_signal_count)
    engagement_score = ENGAGEMENT_FIT.get(
        (request.engagement_level or "unknown").lower(), ENGAGEMENT_FIT["unknown"]
    )
    mql_score = min(100, role_score + industry_score + size_score + signal_score + engagement_score)
    tag = _tag_from_score(mql_score)
    return EmailDraft(
        subject=subject,
        body=body,
        mql_score=mql_score,
        qualification_tag=tag,
    )


async def analyze_company_fit(request: CompanyFitRequest, company_context: str) -> CompanyFitResponse:
    """
    Analyze how our company can help a specific lead using crawled company data (our website)
    and lead intelligence, then return a structured fit analysis and pitch outline.
    """
    # Truncate context to keep prompt within model limits
    max_context_chars = 8000
    if len(company_context) > max_context_chars:
        company_context = company_context[:max_context_chars] + "\n...[truncated]"

    prompt = f"""
You are a senior AI solutions strategist working for a boutique AI consulting & implementation firm.
Your job is to honestly and sharply evaluate how our company can help a specific prospect, and then
outline a brilliant but realistic outbound pitch.

Prospect company:
- Name: {request.lead_company_name}
- Industry: {request.lead_industry}
- Summary / context: {request.lead_description}
- AI opportunity angle (if any): {request.lead_outreach_angle or "N/A"}

Our company data (website content, capabilities, case studies):
{company_context}

TASKS:
1. Analyze where there is a STRONG, REALISTIC FIT between our capabilities and the prospect's context.
2. Call out 3–5 sharp alignment points that a senior buyer would care about (no fluff).
3. Propose 3–5 concrete AI use cases or workflows we could deliver for this prospect, referencing
   our capabilities and case-study style outcomes (metrics, ROI, timelines) where possible.
4. Draft a highly credible email opening & body outline that a founder/CTO would actually want to reply to.
5. Identify the most relevant senior roles to approach inside the prospect (e.g., CTO, Head of Data, COO),
   explain *why* each role is relevant to this specific opportunity, and clearly state any assumptions.

When thinking about roles:
- Use BOTH the prospect context and our company capabilities to decide who actually owns this problem.
- Prefer roles that are realistically involved in buying / sponsoring AI projects at this company size.
- Avoid inventing niche titles; stick to common senior roles (CTO, CDO, COO, VP Operations, Head of Data, CIO, etc.).
- If you are not sure about a role, say so explicitly in the rationale (e.g., "Likely sponsor given X, but not certain").

VERY IMPORTANT:
- Be specific, grounded and non-generic. Avoid buzzword soup.
- If fit is weak, say so and position a narrow, honest wedge instead of overselling.
- Do not hallucinate features that clearly contradict the website content.

Return your answer as valid JSON with the following structure:
{{
  "fit_summary": "2–3 sentence overview of how we can help (or why the fit is limited)",
  "alignment_points": ["bullet 1", "bullet 2", "..."],
  "suggested_use_cases": ["use case 1", "use case 2", "..."],
  "email_opening": "2–3 sentence, highly tailored opening for an email",
  "email_body_outline": "Short paragraph or bullets describing the flow of the body (problems → value → proof → CTA)"
}}
Only return the JSON object, nothing else.
"""

    raw = query_ollama(prompt, max_tokens=900)

    # Try to extract JSON payload
    text = raw.strip()
    if text.startswith("```"):
        # Strip markdown fences if model wrapped output
        parts = text.split("```")
        if len(parts) >= 2:
            text = parts[1]
            if text.lstrip().startswith("json"):
                text = text.lstrip()[4:]
    text = text.strip()

    try:
        data = json.loads(text)
    except Exception:
        # Fallback: wrap raw text in best-effort structure
        data = {
            "fit_summary": text[:600],
            "alignment_points": [],
            "suggested_use_cases": [],
            "email_opening": "",
            "email_body_outline": "",
        }

    def _to_str(val):  # LLM may return list instead of string
        if val is None:
            return ""
        if isinstance(val, list):
            return " ".join(str(v) for v in val).strip()
        return str(val).strip()

    return CompanyFitResponse(
        fit_summary=_to_str(data.get("fit_summary")),
        alignment_points=[p.strip() for p in data.get("alignment_points", []) if isinstance(p, str)],
        suggested_use_cases=[p.strip() for p in data.get("suggested_use_cases", []) if isinstance(p, str)],
        email_opening=_to_str(data.get("email_opening")),
        email_body_outline=_to_str(data.get("email_body_outline")),
    )


async def analyze_decision_makers(
    request: DecisionMakerAnalysisRequest,
    our_company_context: str | None = None,
) -> DecisionMakerAnalysisResponse:
    """
    Separate, role-level decision-maker identification.

    This is NOT about business fit; it is purely about:
    - Which senior roles to target (e.g., CTO, Head of Data, COO)
    - Why those roles are suitable for this opportunity
    - Making assumptions explicit so teams know how strong the mapping is
    """
    # Keep context short to avoid exceeding model limits
    context = (our_company_context or "")[:6000]

    # Surface any already-known decision maker PEOPLE (name + role + context) so
    # the model can anchor its reasoning in real profile data instead of generic roles.
    # Each entry can look like: "Brooks T | Executive | Senior Leadership | LinkedIn snippet..."
    known_profiles = "\n".join(f"- {p}" for p in (request.known_decision_makers or []))

    prompt = f"""
You are an expert in B2B buying committees for AI and automation projects.

Your ONLY task here is **decision-maker identification at the ROLE level** – not pitch copy.

Prospect:
- Company: {request.lead_company_name}
- Industry: {request.lead_industry}
- Company size: {request.company_size or "Unknown"}
- Geography: {request.geography or "Unknown"}
- Summary: {request.lead_description}
- AI opportunity angle: {request.lead_outreach_angle or "N/A"}

Known decision-maker PEOPLE for this account (from LinkedIn or CRM, if any):
{known_profiles or "- None explicitly known; infer typical roles carefully from the context above."}

Our company context (what we actually sell / deliver):
{context}

INSTRUCTIONS:
- Start with the specific PEOPLE listed above (e.g., "john Doe | Executive | Senior Leadership | ...").
- For each known person, decide if they are a **good primary decision-maker / sponsor** for this AI opportunity and explain WHY,
  using their role, department, and the relevance context we have.
- If some important buying roles are *not* represented by the known people, you may add 1–2 additional generic roles, but clearly mark
  them as inferred (e.g., "Inferred: CTO at this organisation, because ...").
- For every person or inferred role, make assumptions explicit (e.g., "Assumes they own the digital strategy budget", "Based on typical mid‑market healthcare org").

Return ONLY valid JSON with this exact structure:
{{
  "recommended_roles": [
    "person or role 1 (e.g., 'John Doe – Executive, Senior Leadership', or 'Inferred: CTO')",
    "person or role 2",
    "..."
  ],
  "role_explanations": [
    "person/role 1: explanation tailored to THIS company and opportunity, including assumptions and why they are a decision-maker.",
    "person/role 2: explanation tailored to THIS company and opportunity, including assumptions.",
    "... more if applicable ..."
  ],
  "overall_summary": "Short 2–3 sentence overview that summarises who to reach out to first and why, including any key assumptions. This summary MUST be grounded in the prospect summary, AI angle, company size, geography, and any known roles above."
}}
Only return the JSON object, with no additional commentary or markdown.
"""

    raw = query_ollama(prompt, max_tokens=900)
    text = raw.strip()
    if text.startswith("```"):
        parts = text.split("```")
        if len(parts) >= 2:
            text = parts[1]
            if text.lstrip().startswith("json"):
                text = text.lstrip()[4:]
    text = text.strip()

    try:
        data = json.loads(text)
    except Exception:
        data = {
            "recommended_roles": [],
            "role_explanations": [text[:600]],
            "overall_summary": "LLM returned unstructured text; treat explanations above as best-effort guidance.",
        }

    roles = [r.strip() for r in data.get("recommended_roles", []) if isinstance(r, str)]
    explanations = [e.strip() for e in data.get("role_explanations", []) if isinstance(e, str)]

    return DecisionMakerAnalysisResponse(
        recommended_roles=roles,
        role_explanations=explanations,
        overall_summary=str(data.get("overall_summary", "") or "").strip(),
    )