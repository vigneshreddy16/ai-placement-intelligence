import json
import logging
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from anthropic import Anthropic

from app.core.config import settings
from app.schemas.opportunity import ExtractedOpportunitySchema

logger = logging.getLogger(__name__)

EXTRACTION_SYSTEM_PROMPT = """You are an expert placement recruitment data extraction engine.
Your job is to extract structured placement/internship details from raw forwarded WhatsApp messages,
Telegram announcements, emails, LinkedIn posts, or career page text.

STRICT RULES:
1. NEVER invent, guess, or fabricate missing information.
2. If a field is not explicitly stated in the text, return null (for scalars) or [] (for arrays).
3. Flag any ambiguous, partially stated, or uncertain fields in `uncertain_fields`.
4. Return ONLY valid JSON matching the exact schema below—no markdown fences, no commentary.

Schema:
{
  "company_name": string | null,
  "job_role": string | null,
  "opportunity_type": "internship" | "full_time" | "internship_ppo" | "unknown",
  "job_description": string | null,
  "eligible_branches": string[],
  "eligible_batches": integer[],
  "min_cgpa": number | null,
  "max_active_backlogs": integer | null,
  "backlog_requirement_text": string | null,
  "required_skills": string[],
  "location": string | null,
  "salary_or_stipend": string | null,
  "application_deadline": string | null (ISO-8601 datetime with timezone if possible, e.g. "2026-12-20T23:59:00+05:30"),
  "application_link": string | null,
  "uncertain_fields": string[],
  "extraction_confidence": number (0.0 to 1.0),
  "extraction_notes": string | null
}
"""


def _parse_datetime_safe(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    text = str(value).strip()
    if not text:
        return None
    # Try standard ISO first
    try:
        dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except ValueError:
        pass
    # Common human formats
    formats = [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d",
        "%d-%m-%Y %H:%M",
        "%d-%m-%Y",
        "%d/%m/%Y %H:%M",
        "%d/%m/%Y",
        "%d %b %Y %I:%M %p",
        "%d %b %Y",
        "%d %B %Y",
        "%b %d, %Y",
        "%B %d, %Y",
    ]
    for fmt in formats:
        try:
            dt = datetime.strptime(text, fmt)
            return dt.replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None


def _strip_json_fences(raw: str) -> str:
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def extract_with_claude(raw_text: str, source_url: Optional[str] = None) -> ExtractedOpportunitySchema:
    """Extract structured recruitment data via Anthropic Claude API."""
    client = Anthropic(api_key=settings.ANTHROPIC_API_KEY)
    current_date = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    user_prompt = (
        f"Current reference timestamp: {current_date}\n"
        f"Source URL (if provided): {source_url or 'None'}\n\n"
        f"Raw Recruitment Text:\n\"\"\"\n{raw_text[:15000]}\n\"\"\""
    )

    response = client.messages.create(
        model=settings.CLAUDE_MODEL,
        max_tokens=1400,
        temperature=0,
        system=EXTRACTION_SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_prompt}],
    )

    text_chunks = [block.text for block in response.content if getattr(block, "type", None) == "text"]
    raw_json_str = _strip_json_fences("\n".join(text_chunks))
    parsed: Dict[str, Any] = json.loads(raw_json_str)

    deadline_dt = _parse_datetime_safe(parsed.get("application_deadline"))
    if parsed.get("application_deadline") and deadline_dt is None:
        uncertain = list(parsed.get("uncertain_fields") or [])
        if "application_deadline" not in uncertain:
            uncertain.append("application_deadline")
        parsed["uncertain_fields"] = uncertain

    parsed["application_deadline"] = deadline_dt
    if not parsed.get("application_link") and source_url:
        parsed["application_link"] = source_url

    parsed["extraction_mode"] = "claude"
    parsed["is_demo"] = False
    return ExtractedOpportunitySchema.model_validate(parsed)


def extract_demo_fallback(raw_text: str, source_url: Optional[str] = None) -> ExtractedOpportunitySchema:
    """
    Deterministic fallback parser used ONLY when ANTHROPIC_API_KEY is not configured.
    Clearly flags extraction_mode='demo_fallback' and is_demo=True; never invents missing fields.
    """
    text = raw_text.strip()
    uncertain: List[str] = []

    # Company detection
    company_name: Optional[str] = None
    company_match = re.search(
        r"(?:company|organization|employer)\s*[:\-]\s*([^\n,|]+)", text, flags=re.IGNORECASE
    )
    if company_match:
        company_name = company_match.group(1).strip()
    else:
        hiring_match = re.search(
            r"\b([A-Z][A-Za-z0-9&.\- ]{1,40}?)\s+(?:is hiring|hiring for|invites applications|campus drive|off-campus)\b",
            text,
        )
        if hiring_match:
            company_name = hiring_match.group(1).strip()
    if not company_name:
        uncertain.append("company_name")

    # Role detection
    job_role: Optional[str] = None
    role_match = re.search(
        r"(?:role|position|job title|profile|opening)\s*[:\-]\s*([^\n,|]+)", text, flags=re.IGNORECASE
    )
    if role_match:
        job_role = role_match.group(1).strip()
    else:
        for pattern in [
            r"\b((?:Software|Backend|Frontend|Full[\s-]?Stack|Data|ML|AI|Cloud|DevOps|QA|Product|Systems?)\s+(?:Engineer|Developer|Analyst|Intern|Associate)(?:\s+Intern)?)\b",
            r"\b(SDE(?:\s*-\s*[1I]|\s+Intern)?|Graduate Engineer Trainee|GET)\b",
        ]:
            m = re.search(pattern, text, flags=re.IGNORECASE)
            if m:
                job_role = m.group(1).strip()
                break
    if not job_role:
        uncertain.append("job_role")

    # Opportunity type
    lower_text = text.lower()
    if "ppo" in lower_text or ("intern" in lower_text and "full" in lower_text):
        opportunity_type = "internship_ppo"
    elif "intern" in lower_text or "stipend" in lower_text:
        opportunity_type = "internship"
    elif any(k in lower_text for k in ["full-time", "full time", "fte", "ctc", "lpa"]):
        opportunity_type = "full_time"
    else:
        opportunity_type = "unknown"
        uncertain.append("opportunity_type")

    # Branches
    branch_patterns = {
        "CSE": r"\b(?:cse|cs|computer science)\b",
        "IT": r"\b(?:it|information technology)\b",
        "ECE": r"\b(?:ece|electronics(?:\s+and\s+communication)?)\b",
        "EEE": r"\b(?:eee|electrical)\b",
        "ME": r"\b(?:me|mechanical)\b",
        "CE": r"\b(?:ce|civil)\b",
        "AI/ML": r"\b(?:ai|ml|artificial intelligence|machine learning|data science)\b",
    }
    eligible_branches: List[str] = []
    if re.search(r"\b(?:all branches|any branch|all streams|any graduate)\b", lower_text):
        eligible_branches = ["ALL"]
    else:
        for branch_code, pat in branch_patterns.items():
            if re.search(pat, lower_text):
                eligible_branches.append(branch_code)

    # Batches (e.g. 2025, 2026, 2027)
    batch_matches = sorted({int(y) for y in re.findall(r"\b(202[4-9]|2030)\b", text)})
    # Exclude year if only part of a date like "Dec 2026" unless batch keyword nearby? Keep conservative:
    batch_context_matches = sorted(
        {
            int(y)
            for y in re.findall(
                r"(?:batch|class of|graduation|pass(?:ing)?\s*out|graduates?)\D{0,25}(202[4-9]|2030)",
                lower_text,
            )
        }
    )
    eligible_batches = batch_context_matches or (batch_matches if "batch" in lower_text else [])

    # Minimum CGPA
    min_cgpa: Optional[float] = None
    cgpa_match = re.search(
        r"(?:cgpa|gpa)\s*(?:>=|>|of|above|min(?:imum)?|at\s*least|:|-)?\s*(\d(?:\.\d{1,2})?)",
        lower_text,
    )
    if cgpa_match:
        val = float(cgpa_match.group(1))
        if 0.0 < val <= 10.0:
            min_cgpa = val

    # Backlogs
    max_active_backlogs: Optional[int] = None
    backlog_text: Optional[str] = None
    if re.search(r"\bno\s+(?:active\s+)?backlogs?\b|\b0\s+(?:active\s+)?backlogs?\b|\bzero\s+backlogs?\b", lower_text):
        max_active_backlogs = 0
        backlog_text = "No active backlogs allowed"
    else:
        bl_match = re.search(r"(?:max(?:imum)?|up\s*to)\s*(\d+)\s*(?:active\s*)?backlogs?", lower_text)
        if bl_match:
            max_active_backlogs = int(bl_match.group(1))
            backlog_text = f"Up to {max_active_backlogs} active backlog(s)"

    # Skills
    known_skills = [
        "Python", "Java", "C++", "JavaScript", "TypeScript", "React", "Node.js", "SQL",
        "PostgreSQL", "MongoDB", "Docker", "Kubernetes", "AWS", "FastAPI", "Django",
        "Spring Boot", "Machine Learning", "Data Structures", "Algorithms", "Git",
    ]
    required_skills = [s for s in known_skills if re.search(rf"\b{re.escape(s.lower())}\b", lower_text)]

    # Location
    location: Optional[str] = None
    loc_match = re.search(r"(?:location|city|work\s*mode)\s*[:\-]\s*([^\n|]+)", text, flags=re.IGNORECASE)
    if loc_match:
        location = loc_match.group(1).strip()[:150]
    elif "remote" in lower_text:
        location = "Remote"

    # Salary / Stipend
    salary_or_stipend: Optional[str] = None
    sal_match = re.search(
        r"(?:ctc|salary|package|stipend|compensation)\s*[:\-]\s*([^\n|]+)", text, flags=re.IGNORECASE
    )
    if sal_match:
        salary_or_stipend = sal_match.group(1).strip()[:120]
    else:
        lpa_match = re.search(r"(\d+(?:\.\d+)?\s*(?:-\s*\d+(?:\.\d+)?)?\s*LPA)", text, flags=re.IGNORECASE)
        if lpa_match:
            salary_or_stipend = lpa_match.group(1).strip()

    # Deadline
    application_deadline: Optional[datetime] = None
    dl_match = re.search(
        r"(?:deadline|last\s*date(?:\s*to\s*apply)?|apply\s*(?:by|before)|closes?\s*(?:on)?)\s*[:\-]?\s*([A-Za-z0-9,:\-/ ]{6,40})",
        text,
        flags=re.IGNORECASE,
    )
    if dl_match:
        candidate = dl_match.group(1).split("\n")[0].strip().rstrip(".")
        application_deadline = _parse_datetime_safe(candidate)
    if application_deadline is None:
        uncertain.append("application_deadline")

    # Application link
    application_link: Optional[str] = None
    url_match = re.search(r"https?://[^\s<>\"')]+", text)
    if url_match:
        application_link = url_match.group(0).rstrip(".,;)")
    elif source_url:
        application_link = source_url
    else:
        uncertain.append("application_link")

    found_count = sum(
        1
        for x in [company_name, job_role, application_deadline, application_link, min_cgpa, salary_or_stipend]
        if x is not None
    )
    confidence = round(min(0.85, 0.25 + found_count * 0.1), 2)

    return ExtractedOpportunitySchema(
        company_name=company_name,
        job_role=job_role,
        opportunity_type=opportunity_type,
        job_description=text[:2000] if text else None,
        eligible_branches=eligible_branches,
        eligible_batches=eligible_batches,
        min_cgpa=min_cgpa,
        max_active_backlogs=max_active_backlogs,
        backlog_requirement_text=backlog_text,
        required_skills=required_skills,
        location=location,
        salary_or_stipend=salary_or_stipend,
        application_deadline=application_deadline,
        application_link=application_link,
        uncertain_fields=uncertain,
        extraction_confidence=confidence,
        extraction_notes=(
            "Demo fallback extraction used because ANTHROPIC_API_KEY is not configured. "
            "Configure ANTHROPIC_API_KEY in .env for Claude AI structured extraction."
        ),
        extraction_mode="demo_fallback",
        is_demo=True,
    )


def extract_opportunity_data(raw_text: str, source_url: Optional[str] = None) -> ExtractedOpportunitySchema:
    """
    Extract structured placement opportunity fields.
    Uses Anthropic Claude API when configured; otherwise falls back to clearly labeled demo extraction.
    """
    if settings.has_anthropic_key:
        try:
            return extract_with_claude(raw_text, source_url=source_url)
        except Exception as exc:
            logger.exception("Claude extraction failed, falling back to demo parser: %s", exc)
            fallback = extract_demo_fallback(raw_text, source_url=source_url)
            fallback.extraction_notes = (
                f"Claude API call failed ({type(exc).__name__}); used fallback parser. "
                "Please review extracted fields."
            )
            return fallback

    return extract_demo_fallback(raw_text, source_url=source_url)
