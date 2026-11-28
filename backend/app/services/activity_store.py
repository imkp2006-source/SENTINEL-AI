"""In-memory activity timeline store for SENTINEL AI incident workflows.

NOTE: Events are stored in Python memory only and reset when the backend restarts.
Events are recorded strictly when actual workflow actions occur; timestamps are
never fabricated for steps that have not happened.
"""

from datetime import datetime, timezone
from threading import Lock
from typing import Optional

from app.models.activity import ActivityEvent, TimelineStage

TIMELINE_MEMORY_NOTE = (
    "In-memory workflow history only: timeline events reset when the backend restarts."
)


def _initial_sample_events() -> list[ActivityEvent]:
    """Seed factual baseline events matching the initial sample incidents."""
    return [
        ActivityEvent(
            event_id="EVT-1",
            incident_id="INC-101",
            stage="INCIDENT_REPORTED",
            event_name="Incident Reported (Sample Seed)",
            timestamp="2026-11-28T17:30:00+00:00",
            status="UNVERIFIED",
            actor="Sample Seed",
            details="Initial demo seed report loaded at startup.",
            is_sample_event=True,
        ),
        ActivityEvent(
            event_id="EVT-2",
            incident_id="INC-101",
            stage="VERIFICATION",
            event_name="Verification Recorded (Sample Seed)",
            timestamp="2026-11-28T17:30:00+00:00",
            status="VERIFIED",
            actor="Sample Seed",
            details="Seeded as VERIFIED sample incident for demonstration.",
            is_sample_event=True,
        ),
        ActivityEvent(
            event_id="EVT-3",
            incident_id="INC-102",
            stage="INCIDENT_REPORTED",
            event_name="Incident Reported (Sample Seed)",
            timestamp="2026-11-28T17:15:00+00:00",
            status="UNVERIFIED",
            actor="Sample Seed",
            details="Initial demo seed report loaded at startup.",
            is_sample_event=True,
        ),
        ActivityEvent(
            event_id="EVT-4",
            incident_id="INC-102",
            stage="VERIFICATION",
            event_name="Verification Recorded (Sample Seed)",
            timestamp="2026-11-28T17:15:00+00:00",
            status="VERIFIED",
            actor="Sample Seed",
            details="Seeded as VERIFIED sample incident for demonstration.",
            is_sample_event=True,
        ),
        ActivityEvent(
            event_id="EVT-5",
            incident_id="INC-103",
            stage="INCIDENT_REPORTED",
            event_name="Incident Reported (Sample Seed)",
            timestamp="2026-11-28T17:00:00+00:00",
            status="UNVERIFIED",
            actor="Sample Seed",
            details="Initial demo seed report loaded as UNVERIFIED for verification testing.",
            is_sample_event=True,
        ),
        ActivityEvent(
            event_id="EVT-6",
            incident_id="INC-104",
            stage="INCIDENT_REPORTED",
            event_name="Incident Reported (Sample Seed)",
            timestamp="2026-11-28T16:40:00+00:00",
            status="UNVERIFIED",
            actor="Sample Seed",
            details="Initial demo seed report loaded at startup.",
            is_sample_event=True,
        ),
        ActivityEvent(
            event_id="EVT-7",
            incident_id="INC-104",
            stage="VERIFICATION",
            event_name="Verification Recorded (Sample Seed)",
            timestamp="2026-11-28T16:40:00+00:00",
            status="VERIFIED",
            actor="Sample Seed",
            details="Seeded as VERIFIED sample incident for demonstration.",
            is_sample_event=True,
        ),
    ]


_timeline_lock = Lock()
_events_store: list[ActivityEvent] = _initial_sample_events()
_next_event_number: int = 8


def record_event(
    incident_id: str,
    stage: TimelineStage,
    event_name: str,
    status: str,
    actor: str,
    details: str,
    timestamp: Optional[str] = None,
) -> ActivityEvent:
    """Append a real workflow event with its actual UTC timestamp."""
    global _next_event_number
    with _timeline_lock:
        event = ActivityEvent(
            event_id=f"EVT-{_next_event_number}",
            incident_id=incident_id,
            stage=stage,
            event_name=event_name,
            timestamp=timestamp or datetime.now(timezone.utc).isoformat(),
            status=status,
            actor=actor,
            details=details,
            is_sample_event=False,
        )
        _next_event_number += 1
        _events_store.append(event)
        return event


def get_incident_timeline(incident_id: str) -> list[ActivityEvent]:
    """Return recorded events for an incident in chronological order."""
    with _timeline_lock:
        return [evt for evt in _events_store if evt.incident_id == incident_id]


def reset_activity_store() -> None:
    """Reset the in-memory timeline back to initial sample events (used in tests)."""
    global _events_store, _next_event_number
    with _timeline_lock:
        _events_store = _initial_sample_events()
        _next_event_number = 8
