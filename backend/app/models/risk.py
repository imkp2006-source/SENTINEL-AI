"""Pydantic request and response schemas for flash-flood risk analysis."""

from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator


class RiskAnalysisRequest(BaseModel):
    """Input payload for evaluating urban flash-flood risk at a location."""

    incident_id: Optional[str] = Field(
        default=None,
        description="Optional incident ID to attach this risk assessment to its timeline.",
    )
    rainfall_mm_per_hour: float = Field(
        ...,
        ge=0,
        description="Rainfall intensity in millimeters per hour (non-negative).",
        examples=[65.0],
    )
    water_level_cm: float = Field(
        ...,
        ge=0,
        description="Observed or estimated surface water depth in centimeters (non-negative).",
        examples=[32.0],
    )
    drainage_condition: Literal["good", "moderate", "poor"] = Field(
        ...,
        description="Local drainage status: good, moderate, or poor.",
        examples=["moderate"],
    )
    location_type: Literal["normal", "low_lying", "underpass"] = Field(
        ...,
        description="Terrain/roadway vulnerability: normal, low_lying, or underpass.",
        examples=["underpass"],
    )

    @field_validator("drainage_condition", "location_type", mode="before")
    @classmethod
    def normalize_enum_text(cls, value):
        """Allow case-insensitive strings with accidental outer spaces."""
        if isinstance(value, str):
            return value.strip().lower()
        return value


class ContributingFactor(BaseModel):
    """Breakdown of how a single input factor contributed to the final score."""

    factor: str
    input_value: str
    normalized_score: float
    weight_percent: int
    weighted_contribution: float
    explanation: str


class RiskAnalysisResponse(BaseModel):
    """Explainable flash-flood risk scoring output."""

    risk_score: int = Field(..., ge=0, le=100)
    risk_level: Literal["LOW", "MODERATE", "HIGH", "CRITICAL"]
    contributing_factors: list[ContributingFactor]
    recommended_action: str
    threshold_disclaimer: str


class DemoZoneRisk(BaseModel):
    """Fictional demonstration zone with inputs and calculated risk analysis."""

    zone_id: str
    zone_name: str
    is_demo: bool = True
    inputs: RiskAnalysisRequest
    analysis: RiskAnalysisResponse


class DemoZonesResponse(BaseModel):
    """Collection of fictional demonstration zones for dashboard testing."""

    is_demo_data: bool = True
    disclaimer: str
    count: int
    zones: list[DemoZoneRisk]
