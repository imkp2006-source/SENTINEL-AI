"""In-memory incident store for SENTINEL AI MVP.

NOTE: There is no database configured yet. All submitted citizen reports are
stored in Python memory and reset whenever the FastAPI backend restarts.
"""

from datetime import datetime, timezone
from threading import Lock

from typing import Optional

from app.models.incident import (
    Incident,
    IncidentCreate,
    IncidentVerificationResponse,
)
from app.services.activity_store import record_event, reset_activity_store
from app.services.incident_verifier import verify_incident_report

IN_MEMORY_NOTE = (
    "In-memory store only: citizen reports reset when the backend restarts."
)


def _initial_sample_incidents() -> list[Incident]:
    """Build clearly labeled initial sample incidents with demo coordinates.

    NOTE: Sample coordinates are fictional demonstration points only and do not
    represent real emergency locations.
    """
    return [
        Incident(
            incident_id="INC-101",
            incident_type="[SAMPLE] Underpass Waterlogging",
            description="Sample incident: Rapid runoff accumulation (~65 cm) blocking two-way traffic.",
            location_name="Sector 4 Civic Underpass",
            latitude=12.9716,
            longitude=77.5946,
            severity="CRITICAL",
            status="VERIFIED",
            created_at="2026-11-28T17:30:00+00:00",
            is_sample=True,
        ),
        Incident(
            incident_id="INC-102",
            incident_type="[SAMPLE] Storm Drain Overflow",
            description="Sample incident: Culvert capacity exceeded (~38 cm) following heavy rainfall.",
            location_name="Market Road Junction",
            latitude=12.9784,
            longitude=77.6032,
            severity="HIGH",
            status="VERIFIED",
            created_at="2026-11-28T17:15:00+00:00",
            is_sample=True,
        ),
        Incident(
            incident_id="INC-103",
            incident_type="[SAMPLE] Low-Lying Street Flooding",
            description="Sample incident: Citizen report indicating curb-level standing water (~22 cm).",
            location_name="Riverside Colony Block B",
            latitude=12.9635,
            longitude=77.5861,
            severity="MODERATE",
            status="UNVERIFIED",
            created_at="2026-11-28T17:00:00+00:00",
            is_sample=True,
        ),
        Incident(
            incident_id="INC-104",
            incident_type="[SAMPLE] Sub-Station Perimeter Runoff",
            description="Sample incident: Surface water (~45 cm) approaching utility perimeter gate.",
            location_name="East Grid Station Access Road",
            latitude=12.9752,
            longitude=77.6118,
            severity="HIGH",
            status="VERIFIED",
            created_at="2026-11-28T16:40:00+00:00",
            is_sample=True,
        ),
    ]


_store_lock = Lock()
_incidents_store: list[Incident] = _initial_sample_incidents()
_next_id_number: int = 105


def list_incidents() -> list[Incident]:
    """Return all stored incidents (newest first)."""
    with _store_lock:
        return list(_incidents_store)


def create_incident(payload: IncidentCreate) -> Incident:
    """Create a new citizen report marked UNVERIFIED and prepend it to memory."""
    global _next_id_number
    with _store_lock:
        incident = Incident(
            incident_id=f"INC-{_next_id_number}",
            incident_type=payload.incident_type,
            description=payload.description,
            location_name=payload.location_name,
            latitude=payload.latitude,
            longitude=payload.longitude,
            severity=payload.severity,
            status="UNVERIFIED",  # Citizen reports always start unverified.
            created_at=datetime.now(timezone.utc).isoformat(),
            is_sample=False,
        )
        _next_id_number += 1
        _incidents_store.insert(0, incident)

    record_event(
        incident_id=incident.incident_id,
        stage="INCIDENT_REPORTED",
        event_name="Incident Reported",
        status=incident.status,
        actor="Citizen Reporter",
        details=(
            f"Submitted '{incident.incident_type}' at {incident.location_name} "
            f"with {incident.severity} severity."
        ),
        timestamp=incident.created_at,
    )
    return incident


def get_incident_by_id(incident_id: str) -> Incident | None:
    """Return a single stored incident by ID, or None if not found."""
    with _store_lock:
        for incident in _incidents_store:
            if incident.incident_id == incident_id:
                return incident
        return None


def update_incident_fields(incident_id: str, **updates) -> Optional[Incident]:
    """Safely update non-report metadata fields (risk/agent status) on a stored incident."""
    with _store_lock:
        for idx, incident in enumerate(_incidents_store):
            if incident.incident_id == incident_id:
                updated = incident.model_copy(update=updates)
                _incidents_store[idx] = updated
                return updated
        return None


def verify_incident_in_store(incident_id: str) -> IncidentVerificationResponse | None:
    """Verify an incident against existing store records while keeping original fields intact.

    Idempotent: if the incident has already been verified/flagged, returns the
    existing verification state without emitting duplicate timeline events.
    """
    with _store_lock:
        target_index = None
        for idx, incident in enumerate(_incidents_store):
            if incident.incident_id == incident_id:
                target_index = idx
                break

        if target_index is None:
            return None

        target = _incidents_store[target_index]
        if target.status != "UNVERIFIED" and target.verified_at is not None:
            return IncidentVerificationResponse(
                incident_id=target.incident_id,
                verification_status=target.status,
                verification_outcome=target.verification_outcome or "VERIFIED",
                explanation=target.verification_explanation
                or "Incident already verified.",
                related_incident_ids=list(target.related_incident_ids),
                checks_passed=[],
                flags=list(target.verification_flags),
                incident=target,
            )

        result = verify_incident_report(target, _incidents_store)
        _incidents_store[target_index] = result.incident

    event_title = (
        "Verification Completed"
        if result.verification_status == "VERIFIED"
        else "Verification Flagged for Manual Review"
    )
    record_event(
        incident_id=incident_id,
        stage="VERIFICATION",
        event_name=event_title,
        status=result.verification_status,
        actor="Verification Module",
        details=result.explanation,
        timestamp=result.incident.verified_at,
    )
    return result


def reset_incidents_store() -> None:
    """Reset the in-memory store back to initial sample incidents (used in tests)."""
    global _incidents_store, _next_id_number
    with _store_lock:
        _incidents_store = _initial_sample_incidents()
        _next_id_number = 105
    reset_activity_store()
