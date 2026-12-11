import re
from dataclasses import dataclass
from datetime import datetime, timezone
from difflib import SequenceMatcher
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from sqlalchemy.orm import Session

from app.models.opportunity import Opportunity
from app.schemas.opportunity import ExtractedOpportunitySchema

TRACKING_PARAMS = {
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content",
    "ref",
    "trk",
    "fbclid",
    "gclid",
    "mc_cid",
    "mc_eid",
}

COMPANY_SUFFIXES = re.compile(
    r"\b(?:pvt|private|ltd|limited|inc|incorporated|llc|llp|corp|corporation|technologies|technology|tech|india|solutions|services)\b",
    flags=re.IGNORECASE,
)


def canonicalize_url(url: Optional[str]) -> Optional[str]:
    if not url:
        return None
    cleaned = url.strip()
    if not cleaned:
        return None
    try:
        parsed = urlparse(cleaned)
        if not parsed.scheme or not parsed.netloc:
            return cleaned.lower()
        filtered_query = [
            (k, v) for k, v in parse_qsl(parsed.query, keep_blank_values=False) if k.lower() not in TRACKING_PARAMS
        ]
        normalized_path = parsed.path.rstrip("/") or "/"
        return urlunparse(
            (
                parsed.scheme.lower(),
                parsed.netloc.lower(),
                normalized_path,
                "",
                urlencode(sorted(filtered_query)),
                "",
            )
        )
    except Exception:
        return cleaned.lower()


def normalize_company(name: Optional[str]) -> str:
    if not name:
        return ""
    s = COMPANY_SUFFIXES.sub(" ", name.lower())
    s = re.sub(r"[^a-z0-9\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def normalize_role(role: Optional[str]) -> str:
    if not role:
        return ""
    s = role.lower()
    replacements = {
        "sde": "software development engineer",
        "swe": "software engineer",
        "ml": "machine learning",
        "ai": "artificial intelligence",
        "qa": "quality assurance",
        "get": "graduate engineer trainee",
        "fullstack": "full stack",
        "full-stack": "full stack",
    }
    tokens = re.sub(r"[^a-z0-9\s]", " ", s).split()
    mapped = [replacements.get(tok, tok) for tok in tokens]
    return " ".join(mapped).strip()


def _text_similarity(a: Optional[str], b: Optional[str]) -> float:
    if not a or not b:
        return 0.0
    a_clean = re.sub(r"\s+", " ", a.lower()).strip()[:1500]
    b_clean = re.sub(r"\s+", " ", b.lower()).strip()[:1500]
    if not a_clean or not b_clean:
        return 0.0
    seq_ratio = SequenceMatcher(None, a_clean, b_clean).ratio()
    a_tokens = set(a_clean.split())
    b_tokens = set(b_clean.split())
    jaccard = len(a_tokens & b_tokens) / max(1, len(a_tokens | b_tokens))
    return max(seq_ratio, jaccard)


def _batches_overlap(b1: List[int], b2: List[int]) -> bool:
    if not b1 or not b2:
        return True  # Unknown batch does not contradict
    return bool(set(b1) & set(b2))


@dataclass
class DeduplicationMatch:
    matched_opportunity: Optional[Opportunity]
    similarity_score: float
    match_reason: Optional[str]
    deadline_conflict: bool


def find_duplicate_opportunity(
    db: Session,
    extracted: ExtractedOpportunitySchema,
) -> DeduplicationMatch:
    """
    Compare company, role, batch, canonical application URL, and description
    against existing active opportunities to identify duplicates.
    """
    cand_url = canonicalize_url(extracted.application_link)
    cand_company = normalize_company(extracted.company_name)
    cand_role = normalize_role(extracted.job_role)

    candidates = (
        db.query(Opportunity)
        .filter(Opportunity.is_archived.is_(False), Opportunity.duplicate_of_id.is_(None))
        .all()
    )

    best_match: Optional[Opportunity] = None
    best_score = 0.0
    best_reason: Optional[str] = None

    for opp in candidates:
        opp_url = opp.canonical_url or canonicalize_url(opp.application_link)
        opp_company = normalize_company(opp.company_name)
        opp_role = normalize_role(opp.job_role)

        # 1. Exact canonical application URL match (with non-contradicting company if known)
        if cand_url and opp_url and cand_url == opp_url:
            company_sim = SequenceMatcher(None, cand_company, opp_company).ratio() if cand_company and opp_company else 1.0
            if company_sim >= 0.5:
                best_match = opp
                best_score = 0.98
                best_reason = "Exact canonical application URL match"
                break

        if not cand_company or not opp_company:
            continue

        company_sim = SequenceMatcher(None, cand_company, opp_company).ratio()
        if company_sim < 0.82:
            continue

        role_sim = SequenceMatcher(None, cand_role, opp_role).ratio() if cand_role and opp_role else 0.5
        batch_ok = _batches_overlap(extracted.eligible_batches, opp.eligible_batches or [])
        desc_sim = _text_similarity(extracted.job_description, opp.job_description)

        composite = (0.40 * company_sim) + (0.35 * role_sim) + (0.15 * desc_sim) + (0.10 * (1.0 if batch_ok else 0.0))
        if batch_ok and (role_sim >= 0.78 or (company_sim >= 0.92 and desc_sim >= 0.72)):
            if composite > best_score:
                best_match = opp
                best_score = round(composite, 3)
                best_reason = (
                    f"Matched company ({company_sim:.0%}), role ({role_sim:.0%}), and description ({desc_sim:.0%})"
                )

    if not best_match:
        return DeduplicationMatch(None, 0.0, None, False)

    # Check for conflicting deadlines (> 2 hours difference)
    deadline_conflict = False
    if extracted.application_deadline and best_match.application_deadline:
        d1 = extracted.application_deadline
        d2 = best_match.application_deadline
        if d1.tzinfo is None:
            d1 = d1.replace(tzinfo=timezone.utc)
        if d2.tzinfo is None:
            d2 = d2.replace(tzinfo=timezone.utc)
        diff_seconds = abs((d1 - d2).total_seconds())
        if diff_seconds > 7200:
            deadline_conflict = True

    return DeduplicationMatch(
        matched_opportunity=best_match,
        similarity_score=best_score,
        match_reason=best_reason,
        deadline_conflict=deadline_conflict,
    )


def merge_opportunity_fields_and_conflicts(
    existing: Opportunity,
    extracted: ExtractedOpportunitySchema,
    source_label: Optional[str],
    deadline_conflict: bool,
) -> None:
    """
    Enrich missing fields on the canonical opportunity without silently overwriting
    existing deadlines; flag conflicting deadlines for admin review.
    """
    if not existing.job_description and extracted.job_description:
        existing.job_description = extracted.job_description
    if not existing.eligible_branches and extracted.eligible_branches:
        existing.eligible_branches = extracted.eligible_branches
    if not existing.eligible_batches and extracted.eligible_batches:
        existing.eligible_batches = extracted.eligible_batches
    if existing.min_cgpa is None and extracted.min_cgpa is not None:
        existing.min_cgpa = extracted.min_cgpa
    if existing.max_active_backlogs is None and extracted.max_active_backlogs is not None:
        existing.max_active_backlogs = extracted.max_active_backlogs
    if not existing.backlog_requirement_text and extracted.backlog_requirement_text:
        existing.backlog_requirement_text = extracted.backlog_requirement_text
    if not existing.location and extracted.location:
        existing.location = extracted.location
    if not existing.salary_or_stipend and extracted.salary_or_stipend:
        existing.salary_or_stipend = extracted.salary_or_stipend
    if not existing.application_link and extracted.application_link:
        existing.application_link = extracted.application_link
        existing.canonical_url = canonicalize_url(extracted.application_link)
    if extracted.required_skills:
        merged_skills = sorted(set((existing.required_skills or []) + extracted.required_skills))
        existing.required_skills = merged_skills

    if existing.application_deadline is None and extracted.application_deadline is not None:
        existing.application_deadline = extracted.application_deadline
    elif deadline_conflict and extracted.application_deadline is not None:
        existing.has_deadline_conflict = True
        existing.needs_admin_review = True
        conflicts: List[Dict[str, Any]] = list(existing.conflicting_deadlines or [])
        existing_iso = (
            existing.application_deadline.isoformat()
            if isinstance(existing.application_deadline, datetime)
            else str(existing.application_deadline)
        )
        new_iso = extracted.application_deadline.isoformat()
        recorded = {item.get("deadline") for item in conflicts}
        if existing_iso not in recorded:
            conflicts.append({"deadline": existing_iso, "source": "Primary record"})
        if new_iso not in recorded:
            conflicts.append({"deadline": new_iso, "source": source_label or "Duplicate source"})
        existing.conflicting_deadlines = conflicts
