"""Pydantic models for citizen flood incident reporting."""

import math
from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator

SeverityLevel = Literal["LOW", "MODERATE", "HIGH", "CRITICAL"]
VerificationStatus = Literal["UNVERIFIED", "VERIFIED", "MANUAL_REVIEW", "REJECTED"]
VerificationOutcome = Literal[
    "VERIFIED",
    "POSSIBLE_DUPLICATE",
    "INCOMPLETE_REPORT",
    "MANUAL_REVIEW_REQUIRED",
]
AgentActivityStatus = Literal[
    "VERIFICATION",
    "RISK_ASSESSMENT",
    "RECOMMENDATION",
    "AWAITING_HUMAN_APPROVAL",
    "MANUAL_REVIEW_REQUIRED",
    "WORKFLOW_ERROR",
]


class IncidentCreate(BaseModel):
    """Input payload for submitting a new citizen flood incident report."""

    incident_type: str = Field(
        ...,
        min_length=2,
        max_length=100,
        description="Short incident category or title (e.g., Underpass Flooding).",
        examples=["Underpass Flooding"],
    )
    description: str = Field(
        ...,
        min_length=5,
        max_length=500,
        description="Details about observed flooding or drainage blockage.",
        examples=["Water depth around 40 cm blocking the northbound lane."],
    )
    location_name: str = Field(
        ...,
        min_length=2,
        max_length=120,
        description="Human-readable street, landmark, or zone name.",
        examples=["Sector 4 Civic Underpass"],
    )
    severity: SeverityLevel = Field(
        ...,
        description="Reported severity: LOW, MODERATE, HIGH, or CRITICAL.",
        examples=["HIGH"],
    )
    latitude: Optional[float] = Field(
        default=None,
        ge=-90.0,
        le=90.0,
        description="Optional WGS84 latitude (-90 to 90).",
        examples=[12.9716],
    )
    longitude: Optional[float] = Field(
        default=None,
        ge=-180.0,
        le=180.0,
        description="Optional WGS84 longitude (-180 to 180).",
        examples=[77.5946],
    )

    @field_validator("incident_type", "description", "location_name", mode="before")
    @classmethod
    def strip_required_text(cls, value):
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("severity", mode="before")
    @classmethod
    def normalize_severity(cls, value):
        if isinstance(value, str):
            return value.strip().upper()
        return value

    @field_validator("latitude", "longitude")
    @classmethod
    def validate_finite_coordinate(cls, value):
        if value is not None and not math.isfinite(value):
            raise ValueError("Coordinate must be a finite number.")
        return value


class Incident(BaseModel):
    """Stored flash-flood incident returned by the API."""

    incident_id: str
    incident_type: str
    description: str
    location_name: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    severity: SeverityLevel
    status: VerificationStatus = "UNVERIFIED"
    created_at: str
    is_sample: bool = False
    verification_outcome: Optional[VerificationOutcome] = None
    verification_explanation: Optional[str] = None
    verification_flags: list[str] = Field(default_factory=list)
    related_incident_ids: list[str] = Field(default_factory=list)
    verified_at: Optional[str] = None
    risk_score: Optional[int] = None
    risk_level: Optional[SeverityLevel] = None
    risk_factors: list[dict] = Field(default_factory=list)
    agent_status: Optional[AgentActivityStatus] = None
    agent_status_message: Optional[str] = None
    agent_error: Optional[str] = None


class OrchestrationResult(BaseModel):
    """Summary returned by the deterministic Agent Orchestrator."""

    incident_id: str
    agent_status: AgentActivityStatus
    progression_stopped: bool
    already_processed: bool = False
    recommendation_id: Optional[str] = None
    message: str
    incident: Incident


class IncidentVerificationResponse(BaseModel):
    """Response schema for POST /api/incidents/{incident_id}/verify."""

    incident_id: str
    verification_status: VerificationStatus
    verification_outcome: VerificationOutcome
    explanation: str
    related_incident_ids: list[str] = Field(default_factory=list)
    checks_passed: list[str] = Field(default_factory=list)
    flags: list[str] = Field(default_factory=list)
    incident: Incident


class IncidentListResponse(BaseModel):
    """Response schema for GET /api/incidents."""

    persistence_mode: str = "in_memory"
    note: str
    count: int
    incidents: list[Incident]
