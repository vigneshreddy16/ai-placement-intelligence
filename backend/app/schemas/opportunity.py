from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ExtractedOpportunitySchema(BaseModel):
    company_name: Optional[str] = None
    job_role: Optional[str] = None
    opportunity_type: Literal["internship", "full_time", "internship_ppo", "unknown"] = "unknown"
    job_description: Optional[str] = None
    eligible_branches: List[str] = Field(default_factory=list)
    eligible_batches: List[int] = Field(default_factory=list)
    min_cgpa: Optional[float] = None
    max_active_backlogs: Optional[int] = None
    backlog_requirement_text: Optional[str] = None
    required_skills: List[str] = Field(default_factory=list)
    location: Optional[str] = None
    salary_or_stipend: Optional[str] = None
    application_deadline: Optional[datetime] = None
    application_link: Optional[str] = None
    uncertain_fields: List[str] = Field(default_factory=list)
    extraction_confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    extraction_notes: Optional[str] = None
    extraction_mode: str = "claude"
    is_demo: bool = False

    @field_validator("eligible_branches", "eligible_batches", "required_skills", "uncertain_fields", mode="before")
    @classmethod
    def _coerce_none_to_list(cls, value: Any) -> Any:
        return [] if value is None else value

    @field_validator("opportunity_type", mode="before")
    @classmethod
    def _coerce_none_type(cls, value: Any) -> Any:
        if value not in {"internship", "full_time", "internship_ppo", "unknown"}:
            return "unknown"
        return value


class OpportunitySubmissionRequest(BaseModel):
    source_type: Literal["web_text", "web_url", "linkedin", "whatsapp_forward"] = "web_text"
    raw_text: Optional[str] = Field(default=None, max_length=25000)
    source_url: Optional[str] = Field(default=None, max_length=1000)
    source_label: Optional[str] = Field(default=None, max_length=255)


class EligibilityReasonItem(BaseModel):
    rule: str
    passed: Optional[bool] = None
    detail: str


class EligibilityInfo(BaseModel):
    status: str
    match_score: float
    summary: str
    reasons: List[EligibilityReasonItem] = Field(default_factory=list)
    evaluated_at: Optional[datetime] = None


class SourceSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    source_type: str
    source_label: Optional[str] = None
    detected_deadline: Optional[datetime] = None
    created_at: datetime
    # Private raw_content only returned when owned by requester or admin
    raw_content: Optional[str] = None


class OpportunityResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    company_name: str
    job_role: str
    opportunity_type: str
    job_description: Optional[str] = None
    eligible_branches: List[str]
    eligible_batches: List[int]
    min_cgpa: Optional[float] = None
    max_active_backlogs: Optional[int] = None
    backlog_requirement_text: Optional[str] = None
    required_skills: List[str]
    location: Optional[str] = None
    salary_or_stipend: Optional[str] = None
    application_deadline: Optional[datetime] = None
    application_link: Optional[str] = None
    extraction_confidence: float
    extraction_mode: str
    is_demo: bool
    uncertain_fields: List[str]
    extraction_notes: Optional[str] = None
    has_deadline_conflict: bool
    conflicting_deadlines: List[Dict[str, Any]]
    needs_admin_review: bool
    is_verified: bool
    created_at: datetime
    updated_at: datetime

    # User-contextualized fields
    eligibility: Optional[EligibilityInfo] = None
    is_saved: bool = False
    application_status: Optional[str] = None
    source_count: int = 1
    sources: List[SourceSummary] = Field(default_factory=list)


class SubmissionResultResponse(BaseModel):
    opportunity: OpportunityResponse
    deduplicated: bool
    matched_existing_id: Optional[str] = None
    deadline_conflict_detected: bool = False
    extraction_mode: str
    message: str
