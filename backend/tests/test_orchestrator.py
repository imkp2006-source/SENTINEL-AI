"""Unit tests for the deterministic SENTINEL AI Agent Orchestrator."""

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.agents.orchestrator import orchestrate_incident
from app.api.incidents import get_timeline, run_incident_orchestration, submit_incident
from app.models.incident import IncidentCreate
from app.services.incident_store import create_incident, reset_incidents_store
from app.services.response_store import (
    get_recommendation_for_incident,
    list_recommendations,
    reset_recommendations_store,
)


class TestAgentOrchestrator(unittest.TestCase):
    def setUp(self):
        reset_incidents_store()
        reset_recommendations_store()

    def tearDown(self):
        reset_recommendations_store()
        reset_incidents_store()

    def test_automatic_progression_after_verified_incident(self):
        created = submit_incident(
            IncidentCreate(
                incident_type="Blocked Underpass Drain",
                description="Standing water around 45 cm blocking the underpass culvert.",
                location_name="West Civic Underpass",
                severity="HIGH",
                latitude=12.971,
                longitude=77.591,
            )
        )

        self.assertEqual(created.status, "VERIFIED")
        self.assertEqual(created.agent_status, "AWAITING_HUMAN_APPROVAL")
        self.assertIsNotNone(created.risk_score)
        self.assertGreater(created.risk_score, 0)
        self.assertIn(created.risk_level, ("MODERATE", "HIGH", "CRITICAL"))
        self.assertEqual(len(created.risk_factors), 4)

        rec = get_recommendation_for_incident(created.incident_id)
        self.assertIsNotNone(rec)
        self.assertIn(rec.priority, ("HIGH", "CRITICAL"))
        self.assertEqual(rec.action_status, "PENDING_APPROVAL")
        self.assertTrue(rec.requires_human_approval)

        timeline = get_timeline(created.incident_id)
        stages = [evt.stage for evt in timeline.events]
        self.assertEqual(
            stages,
            [
                "INCIDENT_REPORTED",
                "VERIFICATION",
                "RISK_ASSESSED",
                "RESPONSE_RECOMMENDED",
            ],
        )

    def test_manual_review_incident_stops_automatic_progression(self):
        flagged = submit_incident(
            IncidentCreate(
                incident_type="Flood",
                description="Water here",
                location_name="TBD",
                severity="MODERATE",
            )
        )

        self.assertEqual(flagged.status, "MANUAL_REVIEW")
        self.assertEqual(flagged.agent_status, "MANUAL_REVIEW_REQUIRED")
        self.assertIsNone(flagged.risk_score)
        self.assertIsNone(get_recommendation_for_incident(flagged.incident_id))

        timeline = get_timeline(flagged.incident_id)
        self.assertEqual(
            [evt.stage for evt in timeline.events],
            ["INCIDENT_REPORTED", "VERIFICATION"],
        )

    def test_duplicate_processing_protection(self):
        created = submit_incident(
            IncidentCreate(
                incident_type="Culvert Overflow",
                description="Drainage grate blocked near the north transit stop.",
                location_name="North Transit Hub",
                severity="MODERATE",
            )
        )

        first_rec_count = len(list_recommendations())
        first_timeline_count = get_timeline(created.incident_id).count

        # Re-running orchestration on the same incident ID must be idempotent
        rerun = run_incident_orchestration(created.incident_id)
        self.assertTrue(rerun.already_processed)
        self.assertEqual(rerun.agent_status, "AWAITING_HUMAN_APPROVAL")
        self.assertEqual(len(list_recommendations()), first_rec_count)
        self.assertEqual(get_timeline(created.incident_id).count, first_timeline_count)

    def test_recommendation_remains_pending_human_approval(self):
        created = submit_incident(
            IncidentCreate(
                incident_type="Substation Surface Runoff",
                description="Water approaching perimeter curb (~55 cm) at power station.",
                location_name="South Grid Access Lane",
                severity="CRITICAL",
            )
        )

        rec = get_recommendation_for_incident(created.incident_id)
        self.assertIsNotNone(rec)
        self.assertEqual(rec.action_status, "PENDING_APPROVAL")
        self.assertTrue(rec.requires_human_approval)

        # No HUMAN_DECISION event should exist before a human operator acts
        stages = [evt.stage for evt in get_timeline(created.incident_id).events]
        self.assertNotIn("HUMAN_DECISION", stages)
        self.assertNotIn("ACTION_STATUS_UPDATED", stages)

    def test_workflow_error_handling_and_clean_retry(self):
        raw_incident = create_incident(
            IncidentCreate(
                incident_type="Roadway Flooding",
                description="Runoff pooling across two lanes near central market.",
                location_name="Central Market Avenue",
                severity="HIGH",
            )
        )

        with patch(
            "app.agents.orchestrator.calculate_flood_risk",
            side_effect=RuntimeError("Simulated risk module failure"),
        ):
            failed = orchestrate_incident(raw_incident.incident_id)

        self.assertEqual(failed.agent_status, "WORKFLOW_ERROR")
        self.assertTrue(failed.progression_stopped)
        self.assertIsNone(failed.incident.risk_score)
        self.assertIsNone(get_recommendation_for_incident(raw_incident.incident_id))

        stages_after_error = [
            evt.stage for evt in get_timeline(raw_incident.incident_id).events
        ]
        self.assertEqual(
            stages_after_error,
            ["INCIDENT_REPORTED", "VERIFICATION", "WORKFLOW_ERROR"],
        )

        # Retrying once recovered completes remaining stages without duplicating VERIFICATION
        recovered = orchestrate_incident(raw_incident.incident_id)
        self.assertEqual(recovered.agent_status, "AWAITING_HUMAN_APPROVAL")
        self.assertFalse(recovered.progression_stopped)

        stages_after_retry = [
            evt.stage for evt in get_timeline(raw_incident.incident_id).events
        ]
        self.assertEqual(stages_after_retry.count("VERIFICATION"), 1)
        self.assertEqual(stages_after_retry.count("RISK_ASSESSED"), 1)
        self.assertEqual(stages_after_retry.count("RESPONSE_RECOMMENDED"), 1)


if __name__ == "__main__":
    unittest.main()
