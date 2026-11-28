"""Deterministic Agent Orchestrator for SENTINEL AI.

Automates the incident-response workflow without external AI APIs or brokers:
1. Triggers incident verification for newly reported incidents.
2. Stops automatic progression if the incident is UNVERIFIED or MANUAL_REVIEW.
3. For VERIFIED incidents, runs deterministic risk assessment and generates a
   PENDING_APPROVAL response recommendation, recording real timeline events.
4. Guards against duplicate processing and records failed stages cleanly.
"""

from threading import Lock

from app.agents.response_agent import (
    _extract_water_depth_from_text,
    _infer_location_type,
)
from app.models.incident import Incident, OrchestrationResult
from app.models.response import ResponseRecommendRequest
from app.risk_analysis.scorer import calculate_flood_risk
from app.services.activity_store import get_incident_timeline, record_event
from app.services.incident_store import (
    get_incident_by_id,
    update_incident_fields,
    verify_incident_in_store,
)
from app.services.response_store import (
    create_recommendation,
    get_recommendation_for_incident,
)

SEVERITY_WATER_PROXY_CM = {
    "LOW": 5.0,
    "MODERATE": 15.0,
    "HIGH": 30.0,
    "CRITICAL": 45.0,
}

_orchestrator_lock = Lock()


def _infer_drainage_from_text(description: str) -> str:
    lowered = description.lower()
    if any(term in lowered for term in ("blocked", "clogged", "overflow", "exceeded")):
        return "poor"
    if any(term in lowered for term in ("clear", "flowing normally")):
        return "good"
    return "moderate"


def _record_stage_error(incident_id: str, stage_label: str, exc: Exception) -> Incident:
    """Record a failed workflow stage without marking it completed."""
    message = f"{stage_label} failed: {exc}"
    record_event(
        incident_id=incident_id,
        stage="WORKFLOW_ERROR",
        event_name=f"Workflow Error ({stage_label})",
        status="WORKFLOW_ERROR",
        actor="Agent Orchestrator",
        details=message,
    )
    updated = update_incident_fields(
        incident_id,
        agent_status="WORKFLOW_ERROR",
        agent_status_message=message,
        agent_error=str(exc),
    )
    return updated or get_incident_by_id(incident_id)


def orchestrate_incident(incident_id: str) -> OrchestrationResult:
    """Run the deterministic multi-step incident workflow with idempotency."""
    with _orchestrator_lock:
        incident = get_incident_by_id(incident_id)
        if incident is None:
            raise LookupError(f"Incident '{incident_id}' not found.")

        existing_rec = get_recommendation_for_incident(incident_id)

        # Idempotency: do not re-process incidents that already reached a terminal automated state.
        if (
            incident.status in ("MANUAL_REVIEW", "REJECTED")
            and incident.agent_status == "MANUAL_REVIEW_REQUIRED"
        ):
            return OrchestrationResult(
                incident_id=incident_id,
                agent_status="MANUAL_REVIEW_REQUIRED",
                progression_stopped=True,
                already_processed=True,
                recommendation_id=existing_rec.recommendation_id if existing_rec else None,
                message=incident.agent_status_message
                or "Incident already flagged for manual review; duplicate processing skipped.",
                incident=incident,
            )

        if (
            incident.status == "VERIFIED"
            and incident.risk_score is not None
            and existing_rec is not None
        ):
            if incident.agent_status != "AWAITING_HUMAN_APPROVAL":
                incident = update_incident_fields(
                    incident_id,
                    agent_status="AWAITING_HUMAN_APPROVAL",
                    agent_error=None,
                    agent_status_message=(
                        f"Recommendation {existing_rec.recommendation_id} awaiting human approval."
                    ),
                )
            return OrchestrationResult(
                incident_id=incident_id,
                agent_status="AWAITING_HUMAN_APPROVAL",
                progression_stopped=False,
                already_processed=True,
                recommendation_id=existing_rec.recommendation_id,
                message=(
                    f"Incident already processed ({existing_rec.recommendation_id}); "
                    "duplicate processing skipped."
                ),
                incident=incident,
            )

        # Stage 1: Verification
        if incident.status == "UNVERIFIED":
            update_incident_fields(
                incident_id,
                agent_status="VERIFICATION",
                agent_error=None,
                agent_status_message="Running automated verification checks...",
            )
            try:
                verify_result = verify_incident_in_store(incident_id)
                if verify_result is None:
                    raise RuntimeError(f"Incident '{incident_id}' vanished during verification.")
                incident = verify_result.incident
            except Exception as exc:
                failed_incident = _record_stage_error(incident_id, "Verification", exc)
                return OrchestrationResult(
                    incident_id=incident_id,
                    agent_status="WORKFLOW_ERROR",
                    progression_stopped=True,
                    already_processed=False,
                    message=f"Verification stage failed: {exc}",
                    incident=failed_incident,
                )

        # Gate: Stop automatic progression if incident is not VERIFIED
        if incident.status != "VERIFIED":
            reason = (
                incident.verification_explanation
                or f"Incident status is {incident.status}."
            )
            stop_message = f"Automatic progression stopped: {reason}"
            incident = update_incident_fields(
                incident_id,
                agent_status="MANUAL_REVIEW_REQUIRED",
                agent_error=None,
                agent_status_message=stop_message,
            )
            return OrchestrationResult(
                incident_id=incident_id,
                agent_status="MANUAL_REVIEW_REQUIRED",
                progression_stopped=True,
                already_processed=False,
                message=stop_message,
                incident=incident,
            )

        # Stage 2: Risk Assessment (skip if already recorded on incident/timeline)
        location_type, _ = _infer_location_type(incident, None)
        parsed_water = _extract_water_depth_from_text(incident.description)
        water_cm = (
            parsed_water
            if parsed_water is not None
            else SEVERITY_WATER_PROXY_CM.get(incident.severity, 15.0)
        )
        drainage = _infer_drainage_from_text(incident.description)

        has_risk_event = any(
            evt.stage == "RISK_ASSESSED" for evt in get_incident_timeline(incident_id)
        )
        if incident.risk_score is None:
            update_incident_fields(
                incident_id,
                agent_status="RISK_ASSESSMENT",
                agent_error=None,
                agent_status_message="Running deterministic flash-flood risk assessment...",
            )
            try:
                risk_result = calculate_flood_risk(
                    rainfall_mm_per_hour=0.0,
                    water_level_cm=water_cm,
                    drainage_condition=drainage,
                    location_type=location_type,
                )
            except Exception as exc:
                failed_incident = _record_stage_error(incident_id, "Risk assessment", exc)
                return OrchestrationResult(
                    incident_id=incident_id,
                    agent_status="WORKFLOW_ERROR",
                    progression_stopped=True,
                    already_processed=False,
                    message=f"Risk assessment stage failed: {exc}",
                    incident=failed_incident,
                )

            incident = update_incident_fields(
                incident_id,
                risk_score=risk_result["risk_score"],
                risk_level=risk_result["risk_level"],
                risk_factors=risk_result["contributing_factors"],
            )

            if not has_risk_event:
                water_note = (
                    f"{water_cm:.1f} cm parsed from report"
                    if parsed_water is not None
                    else f"{water_cm:.1f} cm severity proxy"
                )
                record_event(
                    incident_id=incident_id,
                    stage="RISK_ASSESSED",
                    event_name="Risk Assessed",
                    status=f"{risk_result['risk_level']} ({risk_result['risk_score']}/100)",
                    actor="Risk Scoring Engine",
                    details=(
                        f"Auto-assessed risk score {risk_result['risk_score']}/100 "
                        f"({risk_result['risk_level']}) using {water_note}, "
                        f"{drainage} drainage, {location_type} location "
                        "(no live weather feed connected)."
                    ),
                )

        # Stage 3: Response Recommendation (skip if one already exists)
        if existing_rec is None:
            update_incident_fields(
                incident_id,
                agent_status="RECOMMENDATION",
                agent_error=None,
                agent_status_message="Generating rule-based response recommendation...",
            )
            try:
                existing_rec = create_recommendation(
                    ResponseRecommendRequest(
                        incident_id=incident_id,
                        risk_score=incident.risk_score,
                        risk_level=incident.risk_level,
                        location_type=location_type,
                        water_level_cm=water_cm,
                        drainage_condition=drainage,
                    ),
                    record_risk_event=False,
                )
            except Exception as exc:
                failed_incident = _record_stage_error(incident_id, "Recommendation", exc)
                return OrchestrationResult(
                    incident_id=incident_id,
                    agent_status="WORKFLOW_ERROR",
                    progression_stopped=True,
                    already_processed=False,
                    message=f"Recommendation stage failed: {exc}",
                    incident=failed_incident,
                )

        final_message = (
            f"Automated workflow complete: {existing_rec.recommendation_id} "
            f"(Priority: {existing_rec.priority}) is {existing_rec.action_status} "
            "and requires human approval."
        )
        incident = update_incident_fields(
            incident_id,
            agent_status="AWAITING_HUMAN_APPROVAL",
            agent_error=None,
            agent_status_message=final_message,
        )

        return OrchestrationResult(
            incident_id=incident_id,
            agent_status="AWAITING_HUMAN_APPROVAL",
            progression_stopped=False,
            already_processed=False,
            recommendation_id=existing_rec.recommendation_id,
            message=final_message,
            incident=incident,
        )
