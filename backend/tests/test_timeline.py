"""Unit tests for the in-memory incident activity timeline."""

import sys
import unittest
from pathlib import Path

from fastapi import HTTPException

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.api.incidents import get_timeline, submit_incident
from app.api.response import (
    approve_response,
    update_response_action_status,
)
from app.models.incident import IncidentCreate
from app.models.response import ActionStatusUpdateRequest, ResponseDecisionRequest
from app.services.incident_store import reset_incidents_store
from app.services.response_store import (
    get_recommendation_for_incident,
    reset_recommendations_store,
)


class TestIncidentTimeline(unittest.TestCase):
    def setUp(self):
        reset_incidents_store()
        reset_recommendations_store()

    def tearDown(self):
        reset_recommendations_store()
        reset_incidents_store()

    def test_timeline_records_only_actual_events_without_fabrication(self):
        created = submit_incident(
            IncidentCreate(
                incident_type="Culvert Blockage",
                description="Standing rainwater rising near the east transit stop.",
                location_name="East Transit Plaza",
                severity="HIGH",
            )
        )

        # Automated orchestrator runs report -> verification -> risk -> recommendation,
        # stopping at PENDING_APPROVAL until human approval.
        tl_auto = get_timeline(created.incident_id)
        self.assertEqual(
            [evt.stage for evt in tl_auto.events],
            [
                "INCIDENT_REPORTED",
                "VERIFICATION",
                "RISK_ASSESSED",
                "RESPONSE_RECOMMENDED",
            ],
        )

        rec = get_recommendation_for_incident(created.incident_id)
        self.assertIsNotNone(rec)

        # Approve -> adds HUMAN_DECISION
        approve_response(
            rec.recommendation_id,
            ResponseDecisionRequest(reviewer_note="Dispatched local check."),
        )

        # Status update -> adds ACTION_STATUS_UPDATED
        update_response_action_status(
            rec.recommendation_id,
            ActionStatusUpdateRequest(action_status="IN_PROGRESS"),
        )

        tl_full = get_timeline(created.incident_id)
        stages = [evt.stage for evt in tl_full.events]
        self.assertEqual(
            stages,
            [
                "INCIDENT_REPORTED",
                "VERIFICATION",
                "RISK_ASSESSED",
                "RESPONSE_RECOMMENDED",
                "HUMAN_DECISION",
                "ACTION_STATUS_UPDATED",
            ],
        )
        self.assertIn("Dispatched local check.", tl_full.events[4].details)
        self.assertEqual(tl_full.events[5].status, "IN_PROGRESS")

    def test_timeline_missing_incident_raises_404(self):
        with self.assertRaises(HTTPException) as ctx:
            get_timeline("INC-9999")
        self.assertEqual(ctx.exception.status_code, 404)


if __name__ == "__main__":
    unittest.main()
