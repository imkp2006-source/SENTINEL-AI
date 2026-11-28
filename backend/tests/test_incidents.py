"""Unit tests for citizen incident reporting endpoints and validation."""

import sys
import unittest
from pathlib import Path

from pydantic import ValidationError

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.api.incidents import get_incidents, submit_incident
from app.models.incident import IncidentCreate
from app.services.incident_store import reset_incidents_store
from app.services.response_store import reset_recommendations_store


class TestCitizenIncidentReporting(unittest.TestCase):
    def setUp(self):
        reset_incidents_store()
        reset_recommendations_store()

    def tearDown(self):
        reset_recommendations_store()
        reset_incidents_store()

    def test_successful_submission_runs_automated_workflow_and_persists_in_memory(self):
        payload = IncidentCreate(
            incident_type="Blocked Storm Drain",
            description="Water pooling rapidly near bus stop.",
            location_name="Oak Street Underpass",
            severity="high",
            latitude=12.9716,
            longitude=77.5946,
        )

        created = submit_incident(payload)
        self.assertEqual(created.incident_id, "INC-105")
        self.assertEqual(created.severity, "HIGH")
        self.assertEqual(created.status, "VERIFIED")
        self.assertEqual(created.agent_status, "AWAITING_HUMAN_APPROVAL")
        self.assertIsNotNone(created.risk_score)
        self.assertFalse(created.is_sample)
        self.assertEqual(created.latitude, 12.9716)
        self.assertEqual(created.longitude, 77.5946)
        self.assertTrue(created.created_at)

        listing = get_incidents()
        self.assertEqual(listing.persistence_mode, "in_memory")
        self.assertEqual(listing.count, 5)
        self.assertEqual(listing.incidents[0].incident_id, "INC-105")
        self.assertEqual(listing.incidents[0].status, "VERIFIED")

    def test_submission_without_optional_coordinates_succeeds(self):
        payload = IncidentCreate(
            incident_type="Street Runoff",
            description="Curb-level rainwater accumulating along sidewalk.",
            location_name="Pine Avenue",
            severity="LOW",
        )
        created = submit_incident(payload)
        self.assertIsNone(created.latitude)
        self.assertIsNone(created.longitude)
        self.assertEqual(created.status, "VERIFIED")

    def test_invalid_inputs_are_rejected(self):
        # Invalid severity
        with self.assertRaises(ValidationError):
            IncidentCreate(
                incident_type="Flash Flood",
                description="Heavy water flow on street.",
                location_name="Main Road",
                severity="EXTREME",
            )

        # Blank description after trimming
        with self.assertRaises(ValidationError):
            IncidentCreate(
                incident_type="Flash Flood",
                description="   ",
                location_name="Main Road",
                severity="HIGH",
            )

        # Out-of-range coordinates
        with self.assertRaises(ValidationError):
            IncidentCreate(
                incident_type="Flash Flood",
                description="Heavy water flow on street.",
                location_name="Main Road",
                severity="MODERATE",
                latitude=120.0,
                longitude=77.0,
            )


if __name__ == "__main__":
    unittest.main()
