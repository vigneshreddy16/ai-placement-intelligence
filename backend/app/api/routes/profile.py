from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.opportunity import Opportunity
from app.models.profile import StudentProfile
from app.models.user import User
from app.schemas.profile import StudentProfileResponse, StudentProfileUpdate
from app.services.ingestion import evaluate_and_store_for_user

router = APIRouter(prefix="/profile", tags=["Student Profile"])


@router.get("", response_model=StudentProfileResponse)
def get_profile(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    if not profile:
        profile = StudentProfile(user_id=current_user.id)
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return StudentProfileResponse.model_validate(profile)


@router.put("", response_model=StudentProfileResponse)
def update_profile(
    payload: StudentProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    if not profile:
        profile = StudentProfile(user_id=current_user.id)
        db.add(profile)
        db.flush()

    profile.college = payload.college.strip() if payload.college else None
    profile.branch = payload.branch.strip() if payload.branch else None
    profile.cgpa = payload.cgpa
    profile.graduation_year = payload.graduation_year
    profile.active_backlogs = payload.active_backlogs
    profile.backlog_history = payload.backlog_history
    profile.skills = [s.strip() for s in payload.skills if s.strip()]
    profile.preferred_roles = [r.strip() for r in payload.preferred_roles if r.strip()]
    profile.preferred_locations = [loc.strip() for loc in payload.preferred_locations if loc.strip()]
    profile.notify_web = payload.notify_web
    profile.notify_telegram = payload.notify_telegram
    profile.notify_email = payload.notify_email
    profile.remind_48h = payload.remind_48h
    profile.remind_6h = payload.remind_6h

    if payload.complete_onboarding:
        current_user.onboarding_completed = True

    db.flush()

    # Re-evaluate all active opportunities against updated academic profile
    opps = (
        db.query(Opportunity)
        .filter(Opportunity.is_archived.is_(False), Opportunity.duplicate_of_id.is_(None))
        .all()
    )
    for opp in opps:
        evaluate_and_store_for_user(db, current_user, opp)

    db.commit()
    db.refresh(profile)
    return StudentProfileResponse.model_validate(profile)
