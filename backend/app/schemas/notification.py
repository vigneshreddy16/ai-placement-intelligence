from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class CustomReminderCreateRequest(BaseModel):
    opportunity_id: str
    trigger_at: datetime
    custom_note: Optional[str] = Field(default=None, max_length=255)


class ReminderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    opportunity_id: str
    company_name: Optional[str] = None
    job_role: Optional[str] = None
    application_deadline: Optional[datetime] = None
    reminder_type: str
    trigger_at: datetime
    status: str
    custom_note: Optional[str] = None
    sent_at: Optional[datetime] = None


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    opportunity_id: Optional[str] = None
    title: str
    message: str
    channel: str
    category: str
    is_read: bool
    delivery_status: str
    created_at: datetime
