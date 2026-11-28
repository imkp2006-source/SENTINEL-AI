"""Unit tests for the deterministic SENTINEL AI incident verification module."""

import sys
import unittest
from pathlib import Path

from fastapi import HTTPException

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.api.incidents import get_incidents, submit_incident, verify_incident
from app.models.incident import IncidentCreate
from app.services.incident_store import get_incident_by_id, reset_incidents_store


class TestIncidentVerification(unittest.TestCase):
    def setUp(self):
        reset_incidents_store()

    def tearDown(self):
        reset_incidents_store()

    def test_valid_report_is_verified_and_original_data_preserved(self):
        created = submit_incident(
            IncidentCreate(
                incident_type="Culvert Backflow",
                description="Stormwater backing up over the curb near the transit stop.",
                location_name="Westbridge Transit Plaza",
                severity="HIGH",
                latitude=12.981,
                longitude=77.602,
            )
        )

        result = verify_incident(created.incident_id)
        self.assertEqual(result.verification_status, "VERIFIED")
        self.assertEqual(result.verification_outcome, "VERIFIED")
        self.assertEqual(result.related_incident_ids, [])
        self.assertIn("complete", result.explanation.lower())

        # Original submitted fields remain untouched
        stored = get_incident_by_id(created.incident_id)
        self.assertIsNotNone(stored)
        self.assertEqual(stored.incident_type, "Culvert Backflow")
        self.assertEqual(
            stored.description,
            "Stormwater backing up over the curb near the transit stop.",
        )
        self.assertEqual(stored.location_name, "Westbridge Transit Plaza")
        self.assertEqual(stored.severity, "HIGH")
        self.assertEqual(stored.created_at, created.created_at)
        self.assertEqual(stored.status, "VERIFIED")

    def test_unusual_but_complete_report_is_not_rejected_as_false(self):
        created = submit_incident(
            IncidentCreate(
                incident_type="Basement Ramp Waterfall",
                description="Rainwater cascading down the underground bicycle ramp into level B2.",
                location_name="Central Tech Park Annex",
                severity="MODERATE",
            )
        )

        result = verify_incident(created.incident_id)
        self.assertNotEqual(result.verification_status, "REJECTED")
        self.assertEqual(result.verification_status, "VERIFIED")

    def test_incomplete_report_flagged_for_manual_review(self):
        created = submit_incident(
            IncidentCreate(
                incident_type="Flood",
                description="Water here",
                location_name="TBD",
                severity="MODERATE",
                latitude=12.95,
            )
        )

        result = verify_incident(created.incident_id)
        self.assertEqual(result.verification_status, "MANUAL_REVIEW")
        self.assertEqual(result.verification_outcome, "INCOMPLETE_REPORT")
        self.assertTrue(len(result.flags) >= 2)
        self.assertEqual(created.description, result.incident.description)

    def test_duplicate_report_identifies_related_incident_and_flags_review(self):
        created = submit_incident(
            IncidentCreate(
                incident_type="Underpass Waterlogging",
                description="Rapid runoff accumulation blocking two-way traffic at the underpass.",
                location_name="Sector 4 Civic Underpass",
                severity="CRITICAL",
            )
        )

        result = verify_incident(created.incident_id)
        self.assertEqual(result.verification_status, "MANUAL_REVIEW")
        self.assertEqual(result.verification_outcome, "POSSIBLE_DUPLICATE")
        self.assertIn("INC-101", result.related_incident_ids)
        self.assertIn("INC-101", result.explanation)

        listing = get_incidents()
        self.assertEqual(listing.incidents[0].status, "MANUAL_REVIEW")
        self.assertIn("INC-101", listing.incidents[0].related_incident_ids)

    def test_suspicious_conflicting_report_requires_manual_review(self):
        created = submit_incident(
            IncidentCreate(
                incident_type="Major Flash Flood",
                description="False alarm completely dry road just testing the reporting form.",
                location_name="North Ring Boulevard",
                severity="CRITICAL",
            )
        )

        result = verify_incident(created.incident_id)
        self.assertEqual(result.verification_status, "MANUAL_REVIEW")
        self.assertEqual(result.verification_outcome, "MANUAL_REVIEW_REQUIRED")
        self.assertTrue(len(result.flags) >= 1)

    def test_verify_missing_incident_raises_404(self):
        with self.assertRaises(HTTPException) as ctx:
            verify_incident("INC-9999")
        self.assertEqual(ctx.exception.status_code, 404)


if __name__ == "__main__":
    unittest.main()
