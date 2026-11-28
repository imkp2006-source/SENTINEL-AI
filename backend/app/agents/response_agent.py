"""Deterministic Response Recommendation Agent for SENTINEL AI.

Generates rule-based urban flash-flood response recommendations from stored
incident details and optional risk/water/rainfall observations. Does not use
an LLM to compute numerical risk scores or invent weather data.
"""

from datetime import datetime, timezone
import re
from typing import Optional

from app.models.incident import Incident
from app.models.response import (
    ConfidenceLevel,
    PriorityLevel,
    ResponseRecommendation,
    ResponseRecommendRequest,
)
from app.risk_analysis.scorer import calculate_flood_risk, classify_risk_level

ADVISORY_DISCLAIMER = (
    "Advisory decision-support recommendation only; not an official emergency "
    "instruction or automated dispatch."
)

PRIORITY_TO_RANK = {"LOW": 1, "MODERATE": 2, "HIGH": 3, "CRITICAL": 4}
RANK_TO_PRIORITY = {1: "LOW", 2: "MODERATE", 3: "HIGH", 4: "CRITICAL"}


def _infer_location_type(incident: Incident, override: Optional[str]) -> tuple[str, bool]:
    """Return (location_type, was_inferred_from_text)."""
    if override:
        return override, False

    combined = (
        f"{incident.location_name} {incident.incident_type} {incident.description}"
    ).lower()
    if any(term in combined for term in ("underpass", "tunnel", "subway")):
        return "underpass", True
    if any(
        term in combined
        for term in ("low-lying", "low lying", "basin", "riverside", "basement")
    ):
        return "low_lying", True
    return "normal", True


def _extract_water_depth_from_text(description: str) -> Optional[float]:
    """Extract an explicitly stated '~65 cm' or '40 cm' depth from incident text if present."""
    match = re.search(r"(\d+(?:\.\d+)?)\s*cm\b", description.lower())
    if match:
        return float(match.group(1))
    return None


def _check_approval_eligibility(incident: Incident) -> tuple[bool, Optional[str]]:
    """Only VERIFIED incidents are eligible for normal response approval."""
    if incident.status == "VERIFIED":
        return True, None

    if incident.status == "MANUAL_REVIEW":
        if incident.related_incident_ids:
            related = ", ".join(incident.related_incident_ids)
            return (
                False,
                f"Incident is under MANUAL_REVIEW (possible duplicate of {related}). "
                "Human review is required before response approval.",
            )
        return (
            False,
            "Incident is under MANUAL_REVIEW. Resolve verification flags before approving response.",
        )

    if incident.status == "REJECTED":
        return False, "Incident was REJECTED and is not eligible for response approval."

    return (
        False,
        "Incident is UNVERIFIED. Verify the incident before approving response actions.",
    )


def _build_actions(
    priority: PriorityLevel,
    location_type: str,
    eligible_for_approval: bool,
    verification_status: str,
) -> list[str]:
    """Build cautious, deterministic response actions."""
    if not eligible_for_approval:
        return [
            f"Complete human verification first (incident status is currently {verification_status}).",
            "Hold automated or emergency dispatch until an operator confirms report validity.",
            "Continue passive monitoring for corroborating reports or local gauge readings.",
        ]

    if priority == "CRITICAL":
        if location_type == "underpass":
            return [
                "Restrict underpass entry immediately and set up traffic diversion barricades.",
                "Dispatch emergency field crew and high-capacity dewatering pumps.",
                "Issue localized hazard alert for commuters and nearby transit routes.",
            ]
        return [
            "Escalate to municipal emergency operations and dispatch field response team.",
            "Deploy mobile pumping units and clear critical stormwater outlets.",
            "Broadcast localized route-avoidance advisory for affected streets.",
        ]

    if priority == "HIGH":
        if location_type == "underpass":
            return [
                "Station traffic monitoring and prepare underpass closure if water rises.",
                "Dispatch municipal crew to inspect and clear underpass sump and drains.",
                "Re-check water level at 15-minute intervals.",
            ]
        if location_type == "low_lying":
            return [
                "Alert local response teams to inspect drainage in low-lying blocks.",
                "Prepare portable pumps and sandbags if runoff persists.",
                "Advise residents and drivers in low-lying lanes to use caution.",
            ]
        return [
            "Dispatch drainage maintenance crew to verify and clear storm inlets.",
            "Monitor surface water depth and escalate if runoff expands.",
        ]

    if priority == "MODERATE":
        return [
            "Schedule routine field check of storm grates and roadside drainage.",
            "Keep location on active watch list for worsening rainfall.",
        ]

    return [
        "Maintain standard monitoring; no immediate emergency dispatch required.",
    ]


def generate_response_recommendation(
    recommendation_id: str,
    incident: Incident,
    request: ResponseRecommendRequest,
) -> ResponseRecommendation:
    """Deterministically prioritize and recommend flood response actions."""
    evidence_used: list[str] = [
        f"Incident ID {incident.incident_id} type: {incident.incident_type}",
        f"Incident severity: {incident.severity}",
        f"Verification status: {incident.status}",
    ]

    location_type, inferred_loc = _infer_location_type(incident, request.location_type)
    loc_source = "inferred from incident text" if inferred_loc else "provided in request"
    evidence_used.append(f"Location type: {location_type} ({loc_source})")

    water_level_cm = request.water_level_cm
    water_source = "provided in request"
    if water_level_cm is None:
        water_level_cm = _extract_water_depth_from_text(incident.description)
        water_source = "parsed from incident description"

    if water_level_cm is not None:
        evidence_used.append(f"Water level: {water_level_cm:.1f} cm ({water_source})")
    else:
        evidence_used.append("Water level: not provided")

    if request.rainfall_mm_per_hour is not None:
        evidence_used.append(
            f"Rainfall intensity: {request.rainfall_mm_per_hour:.1f} mm/hr (provided in request)"
        )
    else:
        evidence_used.append("Rainfall intensity: not provided (no weather data invented)")

    # Determine risk level using existing risk scoring engine when inputs exist.
    effective_risk_level = request.risk_level
    computed_risk_score = request.risk_score
    if request.risk_score is not None:
        classified = classify_risk_level(request.risk_score)
        if effective_risk_level is None:
            effective_risk_level = classified
        evidence_used.append(
            f"Risk score provided: {request.risk_score}/100 ({classified})"
        )
    elif (
        effective_risk_level is None
        and request.rainfall_mm_per_hour is not None
        and water_level_cm is not None
    ):
        risk_result = calculate_flood_risk(
            rainfall_mm_per_hour=request.rainfall_mm_per_hour,
            water_level_cm=water_level_cm,
            drainage_condition=request.drainage_condition or "moderate",
            location_type=location_type,
        )
        effective_risk_level = risk_result["risk_level"]
        computed_risk_score = risk_result["risk_score"]
        evidence_used.append(
            f"Calculated risk level via scoring engine: {effective_risk_level} "
            f"(score {risk_result['risk_score']}/100)"
        )
    elif effective_risk_level is not None:
        evidence_used.append(f"Risk level supplied: {effective_risk_level}")
    else:
        evidence_used.append("Risk level: not assessed separately (derived from incident severity)")

    # Compute deterministic priority rank (1=LOW .. 4=CRITICAL).
    priority_rank = PRIORITY_TO_RANK[incident.severity]
    if effective_risk_level is not None:
        priority_rank = max(priority_rank, PRIORITY_TO_RANK[effective_risk_level])

    if location_type == "underpass" and priority_rank >= 2 and priority_rank < 4:
        priority_rank += 1
        evidence_used.append(
            "Priority elevated by 1 tier due to underpass entrapment vulnerability."
        )
    elif location_type == "low_lying" and priority_rank == 2 and (water_level_cm or 0) >= 20:
        priority_rank = 3
        evidence_used.append(
            "Priority elevated to HIGH for low-lying zone with >= 20 cm standing water."
        )

    if water_level_cm is not None:
        if water_level_cm >= 50:
            priority_rank = 4
        elif water_level_cm >= 30:
            priority_rank = max(priority_rank, 3)

    if request.rainfall_mm_per_hour is not None:
        if request.rainfall_mm_per_hour >= 75:
            priority_rank = 4
        elif request.rainfall_mm_per_hour >= 50:
            priority_rank = max(priority_rank, 3)

    priority: PriorityLevel = RANK_TO_PRIORITY[priority_rank]

    eligible, block_reason = _check_approval_eligibility(incident)

    # Rule-based confidence label.
    if not eligible:
        confidence_level: ConfidenceLevel = "LOW"
    elif (
        request.risk_score is not None
        or water_level_cm is not None
        or request.rainfall_mm_per_hour is not None
        or request.risk_level is not None
    ):
        confidence_level = "HIGH"
    else:
        confidence_level = "MODERATE"

    actions = _build_actions(priority, location_type, eligible, incident.status)
    primary_action = actions[0] if actions else "Continue routine monitoring."

    if not eligible:
        explanation = (
            f"Priority assessed as {priority} based on {incident.severity} severity and "
            f"{location_type} context, but incident {incident.incident_id} has status "
            f"{incident.status}. {block_reason}"
        )
    else:
        explanation = (
            f"Priority set to {priority} for verified {location_type} incident "
            f"({incident.incident_type}) at {incident.location_name} "
            f"(severity: {incident.severity}"
            + (f", risk: {effective_risk_level}" if effective_risk_level else "")
            + "). Human operator approval is required before any action."
        )

    now_iso = datetime.now(timezone.utc).isoformat()

    return ResponseRecommendation(
        recommendation_id=recommendation_id,
        incident_id=incident.incident_id,
        incident_type=incident.incident_type,
        location_name=incident.location_name,
        is_sample_incident=incident.is_sample,
        incident_severity=incident.severity,
        verification_status=incident.status,
        risk_score=computed_risk_score,
        risk_level=effective_risk_level,
        priority=priority,
        recommended_action=primary_action,
        recommended_actions=actions,
        reason=explanation,
        explanation=explanation,
        evidence=evidence_used,
        evidence_used=evidence_used,
        confidence=confidence_level,
        confidence_level=confidence_level,
        requires_human_approval=True,
        human_approval_required=True,
        eligible_for_approval=eligible,
        approval_block_reason=block_reason,
        action_status="PENDING_APPROVAL",
        reviewer_note=None,
        advisory_disclaimer=ADVISORY_DISCLAIMER,
        created_at=now_iso,
        updated_at=now_iso,
    )
