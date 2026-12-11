import hashlib
import logging
from typing import Any, Dict, Optional

import httpx
from bs4 import BeautifulSoup
from sqlalchemy.orm import Session

from app.core.security import validate_public_http_url
from app.models.eligibility import EligibilityResult
from app.models.opportunity import Opportunity, OpportunitySource
from app.models.user import User
from app.services.deduplication import (
    canonicalize_url,
    find_duplicate_opportunity,
    merge_opportunity_fields_and_conflicts,
)
from app.services.eligibility import evaluate_eligibility
from app.services.extraction import extract_opportunity_data
from app.services.reminder_service import dispatch_notification_channels, ensure_default_reminders_for_user

logger = logging.getLogger(__name__)

MAX_FETCH_BYTES = 512 * 1024  # 512 KB cap for public URL fetch


def fetch_public_url_text(url: str) -> str:
    """Safely fetch and clean text from a public HTTP(S) URL with SSRF & size guards."""
    safe_url = validate_public_http_url(url)
    headers = {
        "User-Agent": "AI-Placement-Intelligence/1.0 (+public-job-parser)",
        "Accept": "text/html,application/xhtml+xml,text/plain;q=0.9",
    }
    with httpx.Client(timeout=10.0, follow_redirects=False) as client:
        resp = client.get(safe_url, headers=headers)
        if 300 <= resp.status_code < 400 and resp.headers.get("location"):
            redirect_url = validate_public_http_url(resp.headers["location"])
            resp = client.get(redirect_url, headers=headers)
        resp.raise_for_status()
        content_bytes = resp.content[:MAX_FETCH_BYTES]

    content_type = resp.headers.get("content-type", "").lower()
    raw_str = content_bytes.decode("utf-8", errors="ignore")
    if "html" in content_type or "<html" in raw_str.lower():
        soup = BeautifulSoup(raw_str, "html.parser")
        for tag in soup(["script", "style", "noscript", "svg"]):
            tag.decompose()
        title = soup.title.get_text(strip=True) if soup.title else ""
        body_text = soup.get_text(separator="\n", strip=True)
        lines = [line.strip() for line in body_text.splitlines() if line.strip()]
        combined = f"{title}\n\n" + "\n".join(lines)
        return combined[:15000]
    return raw_str[:15000]


def evaluate_and_store_for_user(db: Session, user: User, opportunity: Opportunity) -> EligibilityResult:
    status_val, score, summary, reasons = evaluate_eligibility(opportunity, user.profile)
    existing = (
        db.query(EligibilityResult)
        .filter(EligibilityResult.user_id == user.id, EligibilityResult.opportunity_id == opportunity.id)
        .first()
    )
    if existing:
        existing.status = status_val
        existing.match_score = score
        existing.summary = summary
        existing.reasons = reasons
        result = existing
    else:
        result = EligibilityResult(
            user_id=user.id,
            opportunity_id=opportunity.id,
            status=status_val,
            match_score=score,
            summary=summary,
            reasons=reasons,
        )
        db.add(result)
        db.flush()

    if status_val in {"Eligible", "Needs Verification"}:
        ensure_default_reminders_for_user(db, user, opportunity)

    return result


def evaluate_opportunity_for_all_students(db: Session, opportunity: Opportunity) -> Dict[str, EligibilityResult]:
    students = db.query(User).filter(User.is_active.is_(True)).all()
    results: Dict[str, EligibilityResult] = {}
    for student in students:
        results[student.id] = evaluate_and_store_for_user(db, student, opportunity)
    return results


def ingest_submission(
    db: Session,
    user: User,
    source_type: str,
    raw_text: Optional[str] = None,
    source_url: Optional[str] = None,
    source_label: Optional[str] = None,
    source_identifier: Optional[str] = None,
    is_private: bool = True,
) -> Dict[str, Any]:
    """
    Full ingestion pipeline:
    1. Fetch public URL if needed (SSRF-safe).
    2. Extract structured opportunity fields (Claude AI or labeled fallback).
    3. Run duplicate detection & deadline conflict check.
    4. Persist Opportunity + OpportunitySource.
    5. Run Python rule-based eligibility evaluation for students.
    6. Schedule reminders & send web/Telegram notification.
    """
    combined_text = (raw_text or "").strip()
    fetched_url_note = ""
    if source_url:
        safe_url = validate_public_http_url(source_url)
        if not combined_text:
            combined_text = fetch_public_url_text(safe_url)
            fetched_url_note = f"Fetched public URL: {safe_url}"
        else:
            fetched_url_note = f"Source URL: {safe_url}"

    if not combined_text or len(combined_text) < 10:
        raise ValueError("Please provide placement text (at least 10 characters) or a valid public URL.")

    extracted = extract_opportunity_data(combined_text, source_url=source_url)
    dedupe = find_duplicate_opportunity(db, extracted)
    raw_hash = hashlib.sha256(combined_text.encode("utf-8")).hexdigest()

    if dedupe.matched_opportunity is not None:
        opportunity = dedupe.matched_opportunity
        merge_opportunity_fields_and_conflicts(
            existing=opportunity,
            extracted=extracted,
            source_label=source_label or source_type,
            deadline_conflict=dedupe.deadline_conflict,
        )
        deduplicated = True
    else:
        company = extracted.company_name or "Unknown Company"
        role = extracted.job_role or "Placement Opportunity"
        needs_review = bool(extracted.uncertain_fields) or extracted.extraction_confidence < 0.65

        opportunity = Opportunity(
            company_name=company,
            job_role=role,
            opportunity_type=extracted.opportunity_type,
            job_description=extracted.job_description or combined_text[:2000],
            eligible_branches=extracted.eligible_branches,
            eligible_batches=extracted.eligible_batches,
            min_cgpa=extracted.min_cgpa,
            max_active_backlogs=extracted.max_active_backlogs,
            backlog_requirement_text=extracted.backlog_requirement_text,
            required_skills=extracted.required_skills,
            location=extracted.location,
            salary_or_stipend=extracted.salary_or_stipend,
            application_deadline=extracted.application_deadline,
            application_link=extracted.application_link or source_url,
            canonical_url=canonicalize_url(extracted.application_link or source_url),
            extraction_confidence=extracted.extraction_confidence,
            extraction_mode=extracted.extraction_mode,
            is_demo=extracted.is_demo,
            uncertain_fields=extracted.uncertain_fields,
            extraction_notes=extracted.extraction_notes or fetched_url_note or None,
            needs_admin_review=needs_review,
            created_by_user_id=user.id,
        )
        db.add(opportunity)
        db.flush()
        deduplicated = False

    # Avoid adding exact duplicate source payload to the same opportunity
    existing_source = (
        db.query(OpportunitySource)
        .filter(
            OpportunitySource.opportunity_id == opportunity.id,
            OpportunitySource.raw_hash == raw_hash,
            OpportunitySource.submitted_by_user_id == user.id,
        )
        .first()
    )
    if not existing_source:
        source_row = OpportunitySource(
            opportunity_id=opportunity.id,
            submitted_by_user_id=user.id,
            source_type=source_type,
            source_identifier=source_identifier or source_url,
            source_label=source_label or source_type.replace("_", " ").title(),
            raw_content=combined_text,
            raw_hash=raw_hash,
            extracted_payload=extracted.model_dump(mode="json"),
            detected_deadline=extracted.application_deadline,
            is_private=is_private,
        )
        db.add(source_row)

    all_evals = evaluate_opportunity_for_all_students(db, opportunity)
    user_elig = all_evals.get(user.id) or evaluate_and_store_for_user(db, user, opportunity)

    if dedupe.deadline_conflict:
        dispatch_notification_channels(
            db=db,
            user=user,
            title=f"Deadline Conflict Detected: {opportunity.company_name}",
            message=(
                f"Multiple sources reported different deadlines for {opportunity.company_name} — {opportunity.job_role}. "
                "Flagged for admin verification."
            ),
            opportunity_id=opportunity.id,
            category="conflict_alert",
        )
    elif not deduplicated:
        dispatch_notification_channels(
            db=db,
            user=user,
            title=f"New Opportunity Added: {opportunity.company_name}",
            message=f"{opportunity.job_role} ({user_elig.status}) — {user_elig.summary}",
            opportunity_id=opportunity.id,
            category="new_opportunity",
        )

    db.commit()
    db.refresh(opportunity)
    db.refresh(user_elig)

    return {
        "opportunity": opportunity,
        "eligibility": user_elig,
        "deduplicated": deduplicated,
        "matched_existing_id": opportunity.id if deduplicated else None,
        "deadline_conflict": dedupe.deadline_conflict,
        "extraction_mode": extracted.extraction_mode,
    }
