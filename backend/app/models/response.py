"""Pydantic models for AI-assisted response recommendations and human approval."""

from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator

from app.models.incident import SeverityLevel, VerificationStatus

PriorityLevel = Literal["LOW", "MODERATE", "HIGH", "CRITICAL"]
ConfidenceLevel = Literal["LOW", "MODERATE", "HIGH"]
ActionStatus = Literal[
    "PENDING_APPROVAL",
    "APPROVED",
    "REJECTED",
    "IN_PROGRESS",
    "COMPLETED",
]
UpdatableActionStatus = Literal["IN_PROGRESS", "COMPLETED"]
LocationTypeOption = Literal["normal", "low_lying", "underpass"]
DrainageOption = Literal["good", "moderate", "poor"]


class ResponseRecommendRequest(BaseModel):
    """Input payload for generating a response recommendation for an incident."""

    incident_id: str = Field(
        ...,
        min_length=2,
        description="Existing incident ID (e.g., INC-101).",
        examples=["INC-101"],
    )
    risk_score: Optional[int] = Field(
        default=None,
        ge=0,
        le=100,
        description="Optional pre-computed flash-flood risk score (0-100).",
    )
    risk_level: Optional[PriorityLevel] = Field(
        default=None,
        description="Optional pre-computed risk level (LOW, MODERATE, HIGH, CRITICAL).",
    )
    location_type: Optional[LocationTypeOption] = Field(
        default=None,
        description="Optional location type override: normal, low_lying, or underpass.",
    )
    water_level_cm: Optional[float] = Field(
        default=None,
        ge=0,
        description="Optional observed water level in cm.",
    )
    rainfall_mm_per_hour: Optional[float] = Field(
        default=None,
        ge=0,
        description="Optional rainfall intensity in mm/hr.",
    )
    drainage_condition: Optional[DrainageOption] = Field(
        default=None,
        description="Optional drainage condition: good, moderate, or poor.",
    )

    @field_validator("incident_id", mode="before")
    @classmethod
    def strip_incident_id(cls, value):
        if isinstance(value, str):
            return value.strip()
        return value


class ResponseDecisionRequest(BaseModel):
    """Optional reviewer note when approving or rejecting a recommendation."""

    reviewer_note: Optional[str] = Field(
        default=None,
        max_length=300,
        description="Optional note from the human operator.",
    )


class ActionStatusUpdateRequest(BaseModel):
    """Request payload for updating the execution status of an approved recommendation."""

    action_status: UpdatableActionStatus = Field(
        ...,
        description="Next execution status: IN_PROGRESS or COMPLETED.",
        examples=["IN_PROGRESS"],
    )
    note: Optional[str] = Field(
        default=None,
        max_length=300,
        description="Optional operational status update note.",
    )


class ResponseRecommendation(BaseModel):
    """Stored response recommendation and human approval workflow state."""

    recommendation_id: str
    incident_id: str
    incident_type: str
    location_name: str
    is_sample_incident: bool = False
    incident_severity: SeverityLevel
    verification_status: VerificationStatus
    risk_score: Optional[int] = None
    risk_level: Optional[PriorityLevel] = None
    priority: PriorityLevel
    recommended_action: str
    recommended_actions: list[str]
    reason: str
    explanation: str
    evidence: list[str]
    evidence_used: list[str]
    confidence: ConfidenceLevel
    confidence_level: ConfidenceLevel
    requires_human_approval: bool = True
    human_approval_required: bool = True
    eligible_for_approval: bool
    approval_block_reason: Optional[str] = None
    action_status: ActionStatus = "PENDING_APPROVAL"
    reviewer_note: Optional[str] = None
    advisory_disclaimer: str
    created_at: str
    updated_at: str


class ResponseRecommendationListResponse(BaseModel):
    """Response schema for listing stored response recommendations."""

    persistence_mode: str = "in_memory"
    note: str
    count: int
    recommendations: list[ResponseRecommendation]
