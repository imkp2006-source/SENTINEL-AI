"""In-memory store for response recommendations and human approval workflow.

NOTE: There is no database configured yet. Recommendations and approval states
are stored in Python memory and reset whenever the FastAPI backend restarts.
"""

from datetime import datetime, timezone
from threading import Lock
from typing import Optional

from app.agents.response_agent import (
    _check_approval_eligibility,
    generate_response_recommendation,
)
from app.models.response import ResponseRecommendation, ResponseRecommendRequest
from app.services.activity_store import record_event
from app.services.incident_store import get_incident_by_id

RESPONSE_MEMORY_NOTE = (
    "In-memory store only: recommendations and approval states reset when the backend restarts."
)

_rec_lock = Lock()
_recommendations_store: list[ResponseRecommendation] = []
_next_rec_number: int = 201


def list_recommendations() -> list[ResponseRecommendation]:
    """Return all stored recommendations (newest first), synced with live verification status."""
    with _rec_lock:
        synced: list[ResponseRecommendation] = []
        for idx, rec in enumerate(_recommendations_store):
            incident = get_incident_by_id(rec.incident_id)
            if incident is not None and rec.action_status == "PENDING_APPROVAL":
                eligible, block_reason = _check_approval_eligibility(incident)
                if (
                    rec.verification_status != incident.status
                    or rec.eligible_for_approval != eligible
                    or rec.approval_block_reason != block_reason
                ):
                    rec = rec.model_copy(
                        update={
                            "verification_status": incident.status,
                            "eligible_for_approval": eligible,
                            "approval_block_reason": block_reason,
                        }
                    )
                    _recommendations_store[idx] = rec
            synced.append(rec)
        return synced


def create_recommendation(
    payload: ResponseRecommendRequest,
    record_risk_event: bool = True,
) -> ResponseRecommendation:
    """Generate and store a recommendation for an existing incident."""
    global _next_rec_number
    incident = get_incident_by_id(payload.incident_id)
    if incident is None:
        raise LookupError(f"Incident '{payload.incident_id}' not found.")

    with _rec_lock:
        rec_id = f"REC-{_next_rec_number}"
        recommendation = generate_response_recommendation(rec_id, incident, payload)
        _next_rec_number += 1
        _recommendations_store.insert(0, recommendation)

    if record_risk_event and (
        recommendation.risk_score is not None or recommendation.risk_level is not None
    ):
        risk_status = (
            f"{recommendation.risk_level} ({recommendation.risk_score}/100)"
            if recommendation.risk_score is not None and recommendation.risk_level is not None
            else str(recommendation.risk_level or recommendation.risk_score)
        )
        record_event(
            incident_id=incident.incident_id,
            stage="RISK_ASSESSED",
            event_name="Risk Assessed",
            status=risk_status,
            actor="Risk Scoring Engine",
            details=(
                f"Risk evaluated during response recommendation {recommendation.recommendation_id}."
            ),
            timestamp=recommendation.created_at,
        )

    record_event(
        incident_id=incident.incident_id,
        stage="RESPONSE_RECOMMENDED",
        event_name="Response Recommendation Generated",
        status=recommendation.action_status,
        actor="Response Recommendation Agent",
        details=(
            f"{recommendation.recommendation_id} (Priority: {recommendation.priority}, "
            f"Confidence: {recommendation.confidence}): {recommendation.recommended_action}"
        ),
        timestamp=recommendation.created_at,
    )
    return recommendation


def approve_recommendation(
    recommendation_id: str, reviewer_note: Optional[str] = None
) -> ResponseRecommendation:
    """Approve a pending recommendation only if its incident is VERIFIED."""
    with _rec_lock:
        idx = _find_index(recommendation_id)
        if idx is None:
            raise LookupError(f"Recommendation '{recommendation_id}' not found.")

        rec = _recommendations_store[idx]
        if rec.action_status != "PENDING_APPROVAL":
            raise ValueError(
                f"Recommendation '{recommendation_id}' is already {rec.action_status} and cannot be approved again."
            )

        incident = get_incident_by_id(rec.incident_id)
        if incident is None:
            raise LookupError(f"Linked incident '{rec.incident_id}' not found.")

        if incident.status != "VERIFIED":
            raise ValueError(
                f"Cannot approve response for incident '{incident.incident_id}' because its "
                f"verification status is {incident.status}. Only VERIFIED incidents are eligible."
            )

        updated = rec.model_copy(
            update={
                "verification_status": incident.status,
                "eligible_for_approval": True,
                "approval_block_reason": None,
                "action_status": "APPROVED",
                "reviewer_note": reviewer_note,
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
        )
        _recommendations_store[idx] = updated

    record_event(
        incident_id=updated.incident_id,
        stage="HUMAN_DECISION",
        event_name="Human Approval Granted",
        status=updated.action_status,
        actor="Human Operator",
        details=(
            f"{updated.recommendation_id} approved."
            + (f" Note: {reviewer_note}" if reviewer_note else "")
        ),
        timestamp=updated.updated_at,
    )
    return updated


def reject_recommendation(
    recommendation_id: str, reviewer_note: Optional[str] = None
) -> ResponseRecommendation:
    """Reject a pending response recommendation."""
    with _rec_lock:
        idx = _find_index(recommendation_id)
        if idx is None:
            raise LookupError(f"Recommendation '{recommendation_id}' not found.")

        rec = _recommendations_store[idx]
        if rec.action_status != "PENDING_APPROVAL":
            raise ValueError(
                f"Recommendation '{recommendation_id}' has status {rec.action_status} and cannot be rejected."
            )

        updated = rec.model_copy(
            update={
                "action_status": "REJECTED",
                "reviewer_note": reviewer_note,
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
        )
        _recommendations_store[idx] = updated

    record_event(
        incident_id=updated.incident_id,
        stage="HUMAN_DECISION",
        event_name="Recommendation Rejected",
        status=updated.action_status,
        actor="Human Operator",
        details=(
            f"{updated.recommendation_id} rejected."
            + (f" Note: {reviewer_note}" if reviewer_note else "")
        ),
        timestamp=updated.updated_at,
    )
    return updated


def update_recommendation_status(
    recommendation_id: str, new_status: str, note: Optional[str] = None
) -> ResponseRecommendation:
    """Move an approved recommendation to IN_PROGRESS or COMPLETED."""
    with _rec_lock:
        idx = _find_index(recommendation_id)
        if idx is None:
            raise LookupError(f"Recommendation '{recommendation_id}' not found.")

        rec = _recommendations_store[idx]
        valid_transitions = {
            "APPROVED": {"IN_PROGRESS", "COMPLETED"},
            "IN_PROGRESS": {"COMPLETED"},
        }
        allowed_next = valid_transitions.get(rec.action_status, set())

        if new_status not in allowed_next:
            raise ValueError(
                f"Cannot transition action status from {rec.action_status} to {new_status}. "
                "Recommendations must be APPROVED before moving to IN_PROGRESS or COMPLETED."
            )

        updated = rec.model_copy(
            update={
                "action_status": new_status,
                "reviewer_note": note if note is not None else rec.reviewer_note,
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
        )
        _recommendations_store[idx] = updated

    record_event(
        incident_id=updated.incident_id,
        stage="ACTION_STATUS_UPDATED",
        event_name="Action Status Updated",
        status=updated.action_status,
        actor="Human Operator",
        details=(
            f"{updated.recommendation_id} transitioned to {updated.action_status}."
            + (f" Note: {note}" if note else "")
        ),
        timestamp=updated.updated_at,
    )
    return updated


def get_recommendation_for_incident(
    incident_id: str,
) -> Optional[ResponseRecommendation]:
    """Return the most recent stored recommendation for an incident, if any."""
    with _rec_lock:
        for rec in _recommendations_store:
            if rec.incident_id == incident_id:
                return rec
        return None


def _find_index(recommendation_id: str) -> Optional[int]:
    for idx, rec in enumerate(_recommendations_store):
        if rec.recommendation_id == recommendation_id:
            return idx
    return None


def reset_recommendations_store() -> None:
    """Reset the in-memory recommendation store (used in tests)."""
    global _recommendations_store, _next_rec_number
    with _rec_lock:
        _recommendations_store = []
        _next_rec_number = 201
