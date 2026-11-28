"""FastAPI routes for citizen flood incident reporting and retrieval."""

from fastapi import APIRouter, HTTPException, status

from app.agents.orchestrator import orchestrate_incident
from app.models.activity import IncidentTimelineResponse
from app.models.incident import (
    Incident,
    IncidentCreate,
    IncidentListResponse,
    IncidentVerificationResponse,
    OrchestrationResult,
)
from app.services.activity_store import TIMELINE_MEMORY_NOTE, get_incident_timeline
from app.services.incident_store import (
    IN_MEMORY_NOTE,
    create_incident,
    get_incident_by_id,
    list_incidents,
    verify_incident_in_store,
)

router = APIRouter(prefix="/api/incidents", tags=["Incidents"])


@router.get("", response_model=IncidentListResponse)
def get_incidents():
    """Return stored incidents (sample seed items plus submitted citizen reports)."""
    incidents = list_incidents()
    return IncidentListResponse(
        persistence_mode="in_memory",
        note=IN_MEMORY_NOTE,
        count=len(incidents),
        incidents=incidents,
    )


@router.post("", response_model=Incident, status_code=status.HTTP_201_CREATED)
def submit_incident(payload: IncidentCreate):
    """Accept a citizen report and automatically run the deterministic workflow."""
    try:
        created = create_incident(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    orchestration = orchestrate_incident(created.incident_id)
    return orchestration.incident


@router.post("/{incident_id}/orchestrate", response_model=OrchestrationResult)
def run_incident_orchestration(incident_id: str):
    """Trigger or safely retry the automated workflow for an incident."""
    try:
        return orchestrate_incident(incident_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/{incident_id}/verify", response_model=IncidentVerificationResponse)
def verify_incident(incident_id: str):
    """Run deterministic verification checks on an incident report."""
    result = verify_incident_in_store(incident_id)
    if result is None:
        raise HTTPException(
            status_code=404, detail=f"Incident '{incident_id}' not found."
        )
    return result


@router.get("/{incident_id}/timeline", response_model=IncidentTimelineResponse)
def get_timeline(incident_id: str):
    """Return chronological workflow events recorded for an incident."""
    if get_incident_by_id(incident_id) is None:
        raise HTTPException(
            status_code=404, detail=f"Incident '{incident_id}' not found."
        )
    events = get_incident_timeline(incident_id)
    return IncidentTimelineResponse(
        incident_id=incident_id,
        persistence_mode="in_memory",
        note=TIMELINE_MEMORY_NOTE,
        count=len(events),
        events=events,
    )
