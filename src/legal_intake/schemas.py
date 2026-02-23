from datetime import datetime

from pydantic import BaseModel, EmailStr, Field

from legal_intake.config import settings


# --- Request Type schemas ---


class RequestTypeCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: str = Field(default="", max_length=500)


class RequestTypeUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    is_active: bool | None = None


class RequestTypeResponse(BaseModel):
    id: int
    name: str
    description: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Team Member schemas ---


class TeamMemberCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    email: EmailStr
    specialties: list[str] = Field(default_factory=list)


class TeamMemberUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    email: EmailStr | None = None
    specialties: list[str] | None = None
    is_active: bool | None = None


class TeamMemberResponse(BaseModel):
    id: int
    name: str
    email: str
    specialties: list[str]
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Routing Rule schemas ---


class RoutingRuleCreate(BaseModel):
    request_type_id: int
    team_member_id: int
    priority: int = Field(default=0, ge=0)


class RoutingRuleUpdate(BaseModel):
    request_type_id: int | None = None
    team_member_id: int | None = None
    priority: int | None = Field(default=None, ge=0)
    is_active: bool | None = None


class RoutingRuleResponse(BaseModel):
    id: int
    request_type_id: int
    team_member_id: int
    priority: int
    is_active: bool
    request_type_name: str | None = None
    team_member_name: str | None = None

    model_config = {"from_attributes": True}


# --- Legal Request schemas ---


class LegalRequestCreate(BaseModel):
    title: str = Field(
        ..., min_length=1, max_length=settings.MAX_TITLE_LENGTH
    )
    description: str = Field(
        ..., min_length=1, max_length=settings.MAX_DESCRIPTION_LENGTH
    )
    requester_name: str = Field(..., min_length=1, max_length=200)
    requester_email: EmailStr
    requester_department: str = Field(default="", max_length=100)


class LegalRequestUpdate(BaseModel):
    status: str | None = None
    assigned_to: int | None = None


class LegalRequestResponse(BaseModel):
    id: int
    title: str
    description: str
    requester_name: str
    requester_email: str
    requester_department: str
    request_type: str | None
    urgency: str | None
    urgency_reasoning: str
    extracted_details: dict | None
    classification_method: str
    status: str
    assigned_to: int | None
    assigned_member_name: str | None = None
    created_at: datetime
    updated_at: datetime
    resolved_at: datetime | None

    model_config = {"from_attributes": True}


# --- AI/Triage result schemas ---


class ClassificationResult(BaseModel):
    request_type: str
    confidence: float = Field(ge=0.0, le=1.0)
    method: str  # "ai" or "fallback"


class UrgencyResult(BaseModel):
    urgency: str
    reasoning: str
    method: str  # "ai" or "fallback"


class ExtractionResult(BaseModel):
    details: dict
    method: str  # "ai" or "fallback"


class TriageResult(BaseModel):
    classification: ClassificationResult
    urgency: UrgencyResult
    extraction: ExtractionResult
    assigned_to: int | None = None
    assigned_member_name: str | None = None


# --- Dashboard schemas ---


class DashboardStats(BaseModel):
    total_requests: int
    by_status: dict[str, int]
    queue_depth: int  # new + in_progress


class RequestVolumeByType(BaseModel):
    request_type: str
    count: int


class CycleTimeStats(BaseModel):
    request_type: str
    avg_hours: float
    count: int  # number of resolved requests in this calculation
