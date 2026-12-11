from datetime import datetime, timedelta, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import build_opportunity_response, get_current_user
from app.core.database import get_db
from app.models.application import SavedOpportunity
from app.models.opportunity import Opportunity
from app.models.user import User
from app.schemas.opportunity import (
    OpportunityResponse,
    OpportunitySubmissionRequest,
    SubmissionResultResponse,
)
from app.services.ingestion import evaluate_and_store_for_user, ingest_submission

router = APIRouter(prefix="/opportunities", tags=["Opportunities"])


@router.get("", response_model=List[OpportunityResponse])
def list_opportunities(
    search: Optional[str] = Query(default=None, max_length=200),
    eligibility_status: Optional[str] = Query(default=None),
    opportunity_type: Optional[str] = Query(default=None),
    saved_only: bool = Query(default=False),
    upcoming_hours: Optional[int] = Query(default=None, ge=1, le=720),
    sort_by: str = Query(default="nearest_deadline", pattern="^(nearest_deadline|newest|match_score)$"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    opps = (
        db.query(Opportunity)
        .filter(Opportunity.is_archived.is_(False), Opportunity.duplicate_of_id.is_(None))
        .all()
    )

    now = datetime.now(timezone.utc)
    results: List[OpportunityResponse] = []
    search_q = search.strip().lower() if search else None

    for opp in opps:
        # Ensure evaluation exists
        item = build_opportunity_response(db, opp, current_user, include_sources=False)
        if item.eligibility is None:
            evaluate_and_store_for_user(db, current_user, opp)
            db.commit()
            item = build_opportunity_response(db, opp, current_user, include_sources=False)

        if search_q:
            haystack = " ".join(
                [
                    item.company_name,
                    item.job_role,
                    item.location or "",
                    " ".join(item.required_skills),
                    " ".join(item.eligible_branches),
                ]
            ).lower()
            if search_q not in haystack:
                continue

        if eligibility_status and (not item.eligibility or item.eligibility.status != eligibility_status):
            continue

        if opportunity_type and item.opportunity_type != opportunity_type:
            continue

        if saved_only and not item.is_saved:
            continue

        if upcoming_hours is not None:
            if not item.application_deadline:
                continue
            dl = item.application_deadline
            if dl.tzinfo is None:
                dl = dl.replace(tzinfo=timezone.utc)
            if not (now <= dl <= now + timedelta(hours=upcoming_hours)):
                continue

        results.append(item)

    if sort_by == "nearest_deadline":
        far_future = datetime(2099, 12, 31, tzinfo=timezone.utc)

        def deadline_key(o: OpportunityResponse):
            if not o.application_deadline:
                return (2, far_future)
            dl = o.application_deadline
            if dl.tzinfo is None:
                dl = dl.replace(tzinfo=timezone.utc)
            if dl < now:
                return (1, dl)
            return (0, dl)

        results.sort(key=deadline_key)
    elif sort_by == "match_score":
        results.sort(key=lambda o: o.eligibility.match_score if o.eligibility else 0.0, reverse=True)
    else:
        results.sort(key=lambda o: o.created_at, reverse=True)

    return results


@router.get("/{opportunity_id}", response_model=OpportunityResponse)
def get_opportunity(
    opportunity_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    opp = db.query(Opportunity).filter(Opportunity.id == opportunity_id).first()
    if not opp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Opportunity not found")
    return build_opportunity_response(db, opp, current_user, include_sources=True)


@router.post("/submit", response_model=SubmissionResultResponse, status_code=status.HTTP_201_CREATED)
def submit_opportunity(
    payload: OpportunitySubmissionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        res = ingest_submission(
            db=db,
            user=current_user,
            source_type=payload.source_type,
            raw_text=payload.raw_text,
            source_url=payload.source_url,
            source_label=payload.source_label,
            is_private=True,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Could not process submission: {exc}",
        ) from exc

    opp_resp = build_opportunity_response(db, res["opportunity"], current_user, include_sources=True)
    msg = (
        "Duplicate detected — merged source with existing opportunity."
        if res["deduplicated"]
        else "Opportunity extracted, evaluated, and saved."
    )
    if res["deadline_conflict"]:
        msg += " Conflicting deadline flagged for review."

    return SubmissionResultResponse(
        opportunity=opp_resp,
        deduplicated=res["deduplicated"],
        matched_existing_id=res["matched_existing_id"],
        deadline_conflict_detected=res["deadline_conflict"],
        extraction_mode=res["extraction_mode"],
        message=msg,
    )


@router.post("/{opportunity_id}/save", status_code=status.HTTP_200_OK)
def save_opportunity(
    opportunity_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    opp = db.query(Opportunity).filter(Opportunity.id == opportunity_id).first()
    if not opp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Opportunity not found")
    existing = (
        db.query(SavedOpportunity)
        .filter(SavedOpportunity.user_id == current_user.id, SavedOpportunity.opportunity_id == opportunity_id)
        .first()
    )
    if not existing:
        db.add(SavedOpportunity(user_id=current_user.id, opportunity_id=opportunity_id))
        db.commit()
    return {"saved": True, "opportunity_id": opportunity_id}


@router.delete("/{opportunity_id}/save", status_code=status.HTTP_200_OK)
def unsave_opportunity(
    opportunity_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing = (
        db.query(SavedOpportunity)
        .filter(SavedOpportunity.user_id == current_user.id, SavedOpportunity.opportunity_id == opportunity_id)
        .first()
    )
    if existing:
        db.delete(existing)
        db.commit()
    return {"saved": False, "opportunity_id": opportunity_id}


@router.post("/{opportunity_id}/re-evaluate", response_model=OpportunityResponse)
def reevaluate_opportunity(
    opportunity_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    opp = db.query(Opportunity).filter(Opportunity.id == opportunity_id).first()
    if not opp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Opportunity not found")
    evaluate_and_store_for_user(db, current_user, opp)
    db.commit()
    return build_opportunity_response(db, opp, current_user, include_sources=True)
