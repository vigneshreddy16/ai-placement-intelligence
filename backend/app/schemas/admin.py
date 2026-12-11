from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class AdminOpportunityPatchRequest(BaseModel):
    company_name: Optional[str] = Field(default=None, max_length=200)
    job_role: Optional[str] = Field(default=None, max_length=200)
    opportunity_type: Optional[str] = Field(default=None, max_length=50)
    job_description: Optional[str] = None
    eligible_branches: Optional[List[str]] = None
    eligible_batches: Optional[List[int]] = None
    min_cgpa: Optional[float] = Field(default=None, ge=0.0, le=10.0)
    max_active_backlogs: Optional[int] = Field(default=None, ge=0, le=50)
    backlog_requirement_text: Optional[str] = Field(default=None, max_length=255)
    required_skills: Optional[List[str]] = None
    location: Optional[str] = Field(default=None, max_length=200)
    salary_or_stipend: Optional[str] = Field(default=None, max_length=150)
    application_deadline: Optional[datetime] = None
    application_link: Optional[str] = Field(default=None, max_length=1000)
    is_verified: Optional[bool] = None
    needs_admin_review: Optional[bool] = None
    resolve_deadline_conflict: bool = False
    is_archived: Optional[bool] = None


class AdminMergeDuplicatesRequest(BaseModel):
    primary_opportunity_id: str
    duplicate_opportunity_id: str


class AdminMetricsResponse(BaseModel):
    total_users: int
    total_opportunities: int
    total_sources: int
    pending_review_count: int
    deadline_conflicts_count: int
    demo_opportunities_count: int
    total_applications: int
    pending_reminders: int
