from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class StudentProfileUpdate(BaseModel):
    college: Optional[str] = Field(default=None, max_length=255)
    branch: Optional[str] = Field(default=None, max_length=120)
    cgpa: Optional[float] = Field(default=None, ge=0.0, le=10.0)
    graduation_year: Optional[int] = Field(default=None, ge=2020, le=2035)
    active_backlogs: int = Field(default=0, ge=0, le=50)
    backlog_history: int = Field(default=0, ge=0, le=50)
    skills: List[str] = Field(default_factory=list)
    preferred_roles: List[str] = Field(default_factory=list)
    preferred_locations: List[str] = Field(default_factory=list)
    notify_web: bool = True
    notify_telegram: bool = True
    notify_email: bool = True
    remind_48h: bool = True
    remind_6h: bool = True
    complete_onboarding: bool = True


class StudentProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    college: Optional[str] = None
    branch: Optional[str] = None
    cgpa: Optional[float] = None
    graduation_year: Optional[int] = None
    active_backlogs: int
    backlog_history: int
    skills: List[str]
    preferred_roles: List[str]
    preferred_locations: List[str]
    notify_web: bool
    notify_telegram: bool
    notify_email: bool
    remind_48h: bool
    remind_6h: bool
    updated_at: datetime
