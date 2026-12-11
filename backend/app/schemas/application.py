from datetime import datetime
from typing import Dict, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.opportunity import OpportunityResponse

ApplicationStatusType = Literal["applied", "assessment", "interview", "selected", "rejected"]


class ApplicationUpsertRequest(BaseModel):
    opportunity_id: str
    status: ApplicationStatusType = "applied"
    notes: Optional[str] = Field(default=None, max_length=5000)
    applied_at: Optional[datetime] = None
    assessment_date: Optional[datetime] = None
    interview_date: Optional[datetime] = None


class ApplicationUpdateRequest(BaseModel):
    status: Optional[ApplicationStatusType] = None
    notes: Optional[str] = Field(default=None, max_length=5000)
    applied_at: Optional[datetime] = None
    assessment_date: Optional[datetime] = None
    interview_date: Optional[datetime] = None


class ApplicationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    opportunity_id: str
    status: str
    notes: Optional[str] = None
    applied_at: Optional[datetime] = None
    assessment_date: Optional[datetime] = None
    interview_date: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    opportunity: Optional[OpportunityResponse] = None


class DashboardStatsResponse(BaseModel):
    total_opportunities: int
    eligible_opportunities: int
    needs_verification_count: int
    upcoming_deadlines_48h: int
    upcoming_deadlines_7d: int
    saved_opportunities: int
    total_applications: int
    application_breakdown: Dict[str, int]
    eligibility_breakdown: Dict[str, int]
