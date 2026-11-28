"""FastAPI routes for urban flash-flood risk analysis."""

from fastapi import APIRouter, HTTPException

from app.models.risk import (
    DemoZoneRisk,
    DemoZonesResponse,
    RiskAnalysisRequest,
    RiskAnalysisResponse,
)
from app.risk_analysis.scorer import THRESHOLD_DISCLAIMER, calculate_flood_risk
from app.services.activity_store import record_event
from app.services.incident_store import get_incident_by_id, update_incident_fields

router = APIRouter(prefix="/api/risk", tags=["Risk Analysis"])

# Fictional demonstration zones covering LOW, MODERATE, HIGH, and CRITICAL levels.
DEMO_ZONES = [
    {
        "zone_id": "DEMO-Z1",
        "zone_name": "DEMO Zone - Cedar Valley Underpass",
        "inputs": {
            "rainfall_mm_per_hour": 85.0,
            "water_level_cm": 50.0,
            "drainage_condition": "poor",
            "location_type": "underpass",
        },
    },
    {
        "zone_id": "DEMO-Z2",
        "zone_name": "DEMO Zone - Willow Creek Lowlands",
        "inputs": {
            "rainfall_mm_per_hour": 55.0,
            "water_level_cm": 30.0,
            "drainage_condition": "moderate",
            "location_type": "low_lying",
        },
    },
    {
        "zone_id": "DEMO-Z3",
        "zone_name": "DEMO Zone - Harborview Market Street",
        "inputs": {
            "rainfall_mm_per_hour": 35.0,
            "water_level_cm": 18.0,
            "drainage_condition": "moderate",
            "location_type": "normal",
        },
    },
    {
        "zone_id": "DEMO-Z4",
        "zone_name": "DEMO Zone - Northgate Ridge",
        "inputs": {
            "rainfall_mm_per_hour": 8.0,
            "water_level_cm": 3.0,
            "drainage_condition": "good",
            "location_type": "normal",
        },
    },
]


@router.post("/analyze", response_model=RiskAnalysisResponse)
def analyze_risk(payload: RiskAnalysisRequest):
    """Evaluate urban flash-flood risk from four explainable input factors."""
    linked_incident_id = payload.incident_id.strip() if payload.incident_id else None
    if linked_incident_id:
        if get_incident_by_id(linked_incident_id) is None:
            raise HTTPException(
                status_code=404, detail=f"Incident '{linked_incident_id}' not found."
            )

    try:
        result = calculate_flood_risk(
            rainfall_mm_per_hour=payload.rainfall_mm_per_hour,
            water_level_cm=payload.water_level_cm,
            drainage_condition=payload.drainage_condition,
            location_type=payload.location_type,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if linked_incident_id:
        update_incident_fields(
            linked_incident_id,
            risk_score=result["risk_score"],
            risk_level=result["risk_level"],
            risk_factors=result["contributing_factors"],
        )
        record_event(
            incident_id=linked_incident_id,
            stage="RISK_ASSESSED",
            event_name="Risk Assessed",
            status=f"{result['risk_level']} ({result['risk_score']}/100)",
            actor="Risk Scoring Engine",
            details=(
                f"Risk score {result['risk_score']}/100 ({result['risk_level']}) calculated "
                f"for {payload.rainfall_mm_per_hour} mm/hr rainfall, "
                f"{payload.water_level_cm} cm water level, {payload.drainage_condition} drainage, "
                f"and {payload.location_type} location."
            ),
        )

    return result


@router.get("/zones", response_model=DemoZonesResponse)
def get_demo_risk_zones():
    """Return fictional DEMO urban zones with calculated flash-flood risk scores."""
    evaluated_zones = []
    for zone in DEMO_ZONES:
        inputs = zone["inputs"]
        analysis = calculate_flood_risk(**inputs)
        evaluated_zones.append(
            DemoZoneRisk(
                zone_id=zone["zone_id"],
                zone_name=zone["zone_name"],
                is_demo=True,
                inputs=RiskAnalysisRequest(**inputs),
                analysis=RiskAnalysisResponse(**analysis),
            )
        )

    return DemoZonesResponse(
        is_demo_data=True,
        disclaimer=f"Fictional demo zones only. {THRESHOLD_DISCLAIMER}",
        count=len(evaluated_zones),
        zones=evaluated_zones,
    )
