from datetime import datetime, timedelta, timezone
from typing import Dict, List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import build_opportunity_response, get_current_user
from app.core.database import get_db
from app.models.application import Application, SavedOpportunity
from app.models.eligibility import EligibilityResult
from app.models.opportunity import Opportunity
from app.models.user import User
from app.schemas.application import (
    ApplicationResponse,
    ApplicationUpdateRequest,
    ApplicationUpsertRequest,
    DashboardStatsResponse,
)

router = APIRouter(prefix="/applications", tags=["Applications & Stats"])


@router.get("", response_model=List[ApplicationResponse])
def list_applications(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    apps = (
        db.query(Application)
        .filter(Application.user_id == current_user.id)
        .order_by(Application.updated_at.desc())
        .all()
    )
    out: List[ApplicationResponse] = []
    for app in apps:
        opp = db.query(Opportunity).filter(Opportunity.id == app.opportunity_id).first()
        opp_resp = build_opportunity_response(db, opp, current_user) if opp else None
        out.append(
            ApplicationResponse(
                id=app.id,
                user_id=app.user_id,
                opportunity_id=app.opportunity_id,
                status=app.status,
                notes=app.notes,
                applied_at=app.applied_at,
                assessment_date=app.assessment_date,
                interview_date=app.interview_date,
                created_at=app.created_at,
                updated_at=app.updated_at,
                opportunity=opp_resp,
            )
        )
    return out


@router.post("", response_model=ApplicationResponse, status_code=status.HTTP_201_CREATED)
def upsert_application(
    payload: ApplicationUpsertRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    opp = db.query(Opportunity).filter(Opportunity.id == payload.opportunity_id).first()
    if not opp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Opportunity not found")

    app = (
        db.query(Application)
        .filter(Application.user_id == current_user.id, Application.opportunity_id == payload.opportunity_id)
        .first()
    )
    now = datetime.now(timezone.utc)
    if app:
        app.status = payload.status
        if payload.notes is not None:
            app.notes = payload.notes
        if payload.applied_at is not None:
            app.applied_at = payload.applied_at
        if payload.assessment_date is not None:
            app.assessment_date = payload.assessment_date
        if payload.interview_date is not None:
            app.interview_date = payload.interview_date
    else:
        app = Application(
            user_id=current_user.id,
            opportunity_id=payload.opportunity_id,
            status=payload.status,
            notes=payload.notes,
            applied_at=payload.applied_at or now,
            assessment_date=payload.assessment_date,
            interview_date=payload.interview_date,
        )
        db.add(app)

    db.commit()
    db.refresh(app)
    opp_resp = build_opportunity_response(db, opp, current_user)
    return ApplicationResponse(
        id=app.id,
        user_id=app.user_id,
        opportunity_id=app.opportunity_id,
        status=app.status,
        notes=app.notes,
        applied_at=app.applied_at,
        assessment_date=app.assessment_date,
        interview_date=app.interview_date,
        created_at=app.created_at,
        updated_at=app.updated_at,
        opportunity=opp_resp,
    )


@router.patch("/{application_id}", response_model=ApplicationResponse)
def update_application(
    application_id: str,
    payload: ApplicationUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app = (
        db.query(Application)
        .filter(Application.id == application_id, Application.user_id == current_user.id)
        .first()
    )
    if not app:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application record not found")

    if payload.status is not None:
        app.status = payload.status
    if payload.notes is not None:
        app.notes = payload.notes
    if payload.applied_at is not None:
        app.applied_at = payload.applied_at
    if payload.assessment_date is not None:
        app.assessment_date = payload.assessment_date
    if payload.interview_date is not None:
        app.interview_date = payload.interview_date

    db.commit()
    db.refresh(app)
    opp = db.query(Opportunity).filter(Opportunity.id == app.opportunity_id).first()
    return ApplicationResponse(
        id=app.id,
        user_id=app.user_id,
        opportunity_id=app.opportunity_id,
        status=app.status,
        notes=app.notes,
        applied_at=app.applied_at,
        assessment_date=app.assessment_date,
        interview_date=app.interview_date,
        created_at=app.created_at,
        updated_at=app.updated_at,
        opportunity=build_opportunity_response(db, opp, current_user) if opp else None,
    )


@router.delete("/{application_id}", status_code=status.HTTP_200_OK)
def delete_application(
    application_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app = (
        db.query(Application)
        .filter(Application.id == application_id, Application.user_id == current_user.id)
        .first()
    )
    if not app:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application record not found")
    db.delete(app)
    db.commit()
    return {"deleted": True, "id": application_id}


@router.get("/stats/dashboard", response_model=DashboardStatsResponse)
def get_dashboard_stats(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    active_opps = (
        db.query(Opportunity)
        .filter(Opportunity.is_archived.is_(False), Opportunity.duplicate_of_id.is_(None))
        .all()
    )
    now = datetime.now(timezone.utc)
    in_48h = now + timedelta(hours=48)
    in_7d = now + timedelta(days=7)

    upcoming_48h = 0
    upcoming_7d = 0
    for opp in active_opps:
        dl = opp.application_deadline
        if dl:
            if dl.tzinfo is None:
                dl = dl.replace(tzinfo=timezone.utc)
            if now <= dl <= in_48h:
                upcoming_48h += 1
            if now <= dl <= in_7d:
                upcoming_7d += 1

    elig_rows = db.query(EligibilityResult).filter(EligibilityResult.user_id == current_user.id).all()
    elig_breakdown: Dict[str, int] = {
        "Eligible": 0,
        "Not Eligible": 0,
        "Needs Verification": 0,
        "Insufficient Information": 0,
        "Deadline Passed": 0,
    }
    active_opp_ids = {o.id for o in active_opps}
    for row in elig_rows:
        if row.opportunity_id in active_opp_ids:
            elig_breakdown[row.status] = elig_breakdown.get(row.status, 0) + 1

    saved_count = db.query(SavedOpportunity).filter(SavedOpportunity.user_id == current_user.id).count()
    apps = db.query(Application).filter(Application.user_id == current_user.id).all()
    app_breakdown: Dict[str, int] = {
        "applied": 0,
        "assessment": 0,
        "interview": 0,
        "selected": 0,
        "rejected": 0,
    }
    for a in apps:
        app_breakdown[a.status] = app_breakdown.get(a.status, 0) + 1

    return DashboardStatsResponse(
        total_opportunities=len(active_opps),
        eligible_opportunities=elig_breakdown.get("Eligible", 0),
        needs_verification_count=elig_breakdown.get("Needs Verification", 0),
        upcoming_deadlines_48h=upcoming_48h,
        upcoming_deadlines_7d=upcoming_7d,
        saved_opportunities=saved_count,
        total_applications=len(apps),
        application_breakdown=app_breakdown,
        eligibility_breakdown=elig_breakdown,
    )
