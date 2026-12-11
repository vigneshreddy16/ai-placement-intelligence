from app.schemas.admin import (
    AdminMetricsResponse,
    AdminMergeDuplicatesRequest,
    AdminOpportunityPatchRequest,
)
from app.schemas.application import (
    ApplicationResponse,
    ApplicationUpdateRequest,
    ApplicationUpsertRequest,
    DashboardStatsResponse,
)
from app.schemas.auth import AuthResponse, UserLoginRequest, UserPublic, UserRegisterRequest
from app.schemas.integration import IntegrationStatusResponse, TelegramSimulatedForwardRequest
from app.schemas.notification import CustomReminderCreateRequest, NotificationResponse, ReminderResponse
from app.schemas.opportunity import (
    EligibilityInfo,
    EligibilityReasonItem,
    ExtractedOpportunitySchema,
    OpportunityResponse,
    OpportunitySubmissionRequest,
    SourceSummary,
    SubmissionResultResponse,
)
from app.schemas.profile import StudentProfileResponse, StudentProfileUpdate

__all__ = [
    "UserRegisterRequest",
    "UserLoginRequest",
    "UserPublic",
    "AuthResponse",
    "StudentProfileUpdate",
    "StudentProfileResponse",
    "ExtractedOpportunitySchema",
    "OpportunitySubmissionRequest",
    "EligibilityReasonItem",
    "EligibilityInfo",
    "SourceSummary",
    "OpportunityResponse",
    "SubmissionResultResponse",
    "ApplicationUpsertRequest",
    "ApplicationUpdateRequest",
    "ApplicationResponse",
    "DashboardStatsResponse",
    "CustomReminderCreateRequest",
    "ReminderResponse",
    "NotificationResponse",
    "IntegrationStatusResponse",
    "TelegramSimulatedForwardRequest",
    "AdminOpportunityPatchRequest",
    "AdminMergeDuplicatesRequest",
    "AdminMetricsResponse",
]
