from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import build_opportunity_response, get_current_admin
from app.core.database import get_db
from app.models.application import Application
from app.models.notification import Reminder
from app.models.opportunity import Opportunity, OpportunitySource
from app.models.user import User
from app.schemas.admin import AdminMergeDuplicatesRequest, AdminMetricsResponse, AdminOpportunityPatchRequest
from app.schemas.opportunity import OpportunityResponse
from app.services.deduplication import canonicalize_url
from app.services.ingestion import evaluate_opportunity_for_all_students

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/metrics", response_model=AdminMetricsResponse)
def get_admin_metrics(
    _admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    return AdminMetricsResponse(
        total_users=db.query(User).count(),
        total_opportunities=db.query(Opportunity).filter(Opportunity.is_archived.is_(False)).count(),
        total_sources=db.query(OpportunitySource).count(),
        pending_review_count=db.query(Opportunity)
        .filter(Opportunity.needs_admin_review.is_(True), Opportunity.is_archived.is_(False))
        .count(),
        deadline_conflicts_count=db.query(Opportunity)
        .filter(Opportunity.has_deadline_conflict.is_(True), Opportunity.is_archived.is_(False))
        .count(),
        demo_opportunities_count=db.query(Opportunity)
        .filter(Opportunity.is_demo.is_(True), Opportunity.is_archived.is_(False))
        .count(),
        total_applications=db.query(Application).count(),
        pending_reminders=db.query(Reminder).filter(Reminder.status == "pending").count(),
    )


@router.get("/opportunities", response_model=List[OpportunityResponse])
def list_admin_opportunities(
    filter_mode: Optional[str] = Query(default="all", pattern="^(all|needs_review|has_conflict|archived)$"),
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    query = db.query(Opportunity)
    if filter_mode == "needs_review":
        query = query.filter(Opportunity.needs_admin_review.is_(True), Opportunity.is_archived.is_(False))
    elif filter_mode == "has_conflict":
        query = query.filter(Opportunity.has_deadline_conflict.is_(True), Opportunity.is_archived.is_(False))
    elif filter_mode == "archived":
        query = query.filter(Opportunity.is_archived.is_(True))
    else:
        query = query.filter(Opportunity.is_archived.is_(False))

    opps = query.order_by(Opportunity.created_at.desc()).all()
    return [build_opportunity_response(db, opp, admin, include_sources=True) for opp in opps]


@router.patch("/opportunities/{opportunity_id}", response_model=OpportunityResponse)
def patch_opportunity(
    opportunity_id: str,
    payload: AdminOpportunityPatchRequest,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    opp = db.query(Opportunity).filter(Opportunity.id == opportunity_id).first()
    if not opp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Opportunity not found")

    update_data = payload.model_dump(exclude_unset=True)
    resolve_conflict = update_data.pop("resolve_deadline_conflict", False)

    for field, value in update_data.items():
        setattr(opp, field, value)

    if "application_link" in update_data:
        opp.canonical_url = canonicalize_url(opp.application_link)

    if resolve_conflict:
        opp.has_deadline_conflict = False
        opp.conflicting_deadlines = []

    if payload.is_verified:
        opp.uncertain_fields = []
        opp.needs_admin_review = False

    db.flush()
    evaluate_opportunity_for_all_students(db, opp)
    db.commit()
    db.refresh(opp)
    return build_opportunity_response(db, opp, admin, include_sources=True)


@router.post("/opportunities/merge", response_model=OpportunityResponse)
def merge_duplicates(
    payload: AdminMergeDuplicatesRequest,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    if payload.primary_opportunity_id == payload.duplicate_opportunity_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot merge an opportunity into itself")

    primary = db.query(Opportunity).filter(Opportunity.id == payload.primary_opportunity_id).first()
    duplicate = db.query(Opportunity).filter(Opportunity.id == payload.duplicate_opportunity_id).first()
    if not primary or not duplicate:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="One or both opportunities not found")

    # Move all sources to primary
    db.query(OpportunitySource).filter(OpportunitySource.opportunity_id == duplicate.id).update(
        {"opportunity_id": primary.id}
    )

    if (
        primary.application_deadline
        and duplicate.application_deadline
        and primary.application_deadline != duplicate.application_deadline
    ):
        primary.has_deadline_conflict = True
        primary.needs_admin_review = True
        conflicts = list(primary.conflicting_deadlines or [])
        conflicts.append(
            {
                "deadline": duplicate.application_deadline.isoformat(),
                "source": f"Merged from {duplicate.company_name} ({duplicate.id[:8]})",
            }
        )
        primary.conflicting_deadlines = conflicts

    duplicate.duplicate_of_id = primary.id
    duplicate.is_archived = True
    evaluate_opportunity_for_all_students(db, primary)
    db.commit()
    db.refresh(primary)
    return build_opportunity_response(db, primary, admin, include_sources=True)
