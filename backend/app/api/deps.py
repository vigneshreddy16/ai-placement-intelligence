from typing import Optional

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_token
from app.models.application import Application, SavedOpportunity
from app.models.eligibility import EligibilityResult
from app.models.opportunity import Opportunity
from app.models.user import User
from app.schemas.opportunity import EligibilityInfo, EligibilityReasonItem, OpportunityResponse, SourceSummary

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    credentials_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication token",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_token(token)
        if payload.get("type") != "access":
            raise credentials_exc
        user_id: Optional[str] = payload.get("sub")
        if not user_id:
            raise credentials_exc
    except jwt.PyJWTError as exc:
        raise credentials_exc from exc

    user = db.query(User).filter(User.id == user_id, User.is_active.is_(True)).first()
    if not user:
        raise credentials_exc
    return user


def get_current_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator privileges required",
        )
    return current_user


def build_opportunity_response(
    db: Session,
    opp: Opportunity,
    user: User,
    include_sources: bool = False,
) -> OpportunityResponse:
    elig_row = (
        db.query(EligibilityResult)
        .filter(EligibilityResult.user_id == user.id, EligibilityResult.opportunity_id == opp.id)
        .first()
    )
    elig_info = None
    if elig_row:
        elig_info = EligibilityInfo(
            status=elig_row.status,
            match_score=elig_row.match_score,
            summary=elig_row.summary,
            reasons=[EligibilityReasonItem(**r) for r in (elig_row.reasons or [])],
            evaluated_at=elig_row.evaluated_at,
        )

    is_saved = (
        db.query(SavedOpportunity)
        .filter(SavedOpportunity.user_id == user.id, SavedOpportunity.opportunity_id == opp.id)
        .first()
        is not None
    )
    app_row = (
        db.query(Application)
        .filter(Application.user_id == user.id, Application.opportunity_id == opp.id)
        .first()
    )

    sources_list = []
    source_count = len(opp.sources or [])
    if include_sources:
        for src in opp.sources or []:
            # User data isolation: only expose raw_content if source is public, owned by user, or requester is admin
            can_view_raw = (not src.is_private) or (src.submitted_by_user_id == user.id) or (user.role == "admin")
            sources_list.append(
                SourceSummary(
                    id=src.id,
                    source_type=src.source_type,
                    source_label=src.source_label,
                    detected_deadline=src.detected_deadline,
                    created_at=src.created_at,
                    raw_content=src.raw_content if can_view_raw else None,
                )
            )

    return OpportunityResponse(
        id=opp.id,
        company_name=opp.company_name,
        job_role=opp.job_role,
        opportunity_type=opp.opportunity_type,
        job_description=opp.job_description,
        eligible_branches=opp.eligible_branches or [],
        eligible_batches=opp.eligible_batches or [],
        min_cgpa=opp.min_cgpa,
        max_active_backlogs=opp.max_active_backlogs,
        backlog_requirement_text=opp.backlog_requirement_text,
        required_skills=opp.required_skills or [],
        location=opp.location,
        salary_or_stipend=opp.salary_or_stipend,
        application_deadline=opp.application_deadline,
        application_link=opp.application_link,
        extraction_confidence=opp.extraction_confidence,
        extraction_mode=opp.extraction_mode,
        is_demo=opp.is_demo,
        uncertain_fields=opp.uncertain_fields or [],
        extraction_notes=opp.extraction_notes,
        has_deadline_conflict=opp.has_deadline_conflict,
        conflicting_deadlines=opp.conflicting_deadlines or [],
        needs_admin_review=opp.needs_admin_review,
        is_verified=opp.is_verified,
        created_at=opp.created_at,
        updated_at=opp.updated_at,
        eligibility=elig_info,
        is_saved=is_saved,
        application_status=app_row.status if app_row else None,
        source_count=source_count,
        sources=sources_list,
    )
