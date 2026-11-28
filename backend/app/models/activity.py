"""Pydantic models for the incident workflow activity timeline."""

from typing import Literal
from pydantic import BaseModel

TimelineStage = Literal[
    "INCIDENT_REPORTED",
    "VERIFICATION",
    "RISK_ASSESSED",
    "RESPONSE_RECOMMENDED",
    "HUMAN_DECISION",
    "ACTION_STATUS_UPDATED",
    "WORKFLOW_ERROR",
]


class ActivityEvent(BaseModel):
    """A single recorded workflow event for an incident."""

    event_id: str
    incident_id: str
    stage: TimelineStage
    event_name: str
    timestamp: str
    status: str
    actor: str
    details: str
    is_sample_event: bool = False


class IncidentTimelineResponse(BaseModel):
    """Chronological workflow event timeline for a single incident."""

    incident_id: str
    persistence_mode: str = "in_memory"
    note: str
    count: int
    events: list[ActivityEvent]
