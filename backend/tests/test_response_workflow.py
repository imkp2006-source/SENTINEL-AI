"""Unit and endpoint handler tests for response recommendations and human approval."""

import sys
import unittest
from pathlib import Path

from fastapi import HTTPException

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.api.incidents import submit_incident, verify_incident
from app.api.response import (
    approve_response,
    get_recommendations,
    recommend_response,
    reject_response,
    update_response_action_status,
)
from app.models.incident import IncidentCreate
from app.models.response import (
    ActionStatusUpdateRequest,
    ResponseDecisionRequest,
    ResponseRecommendRequest,
)
from app.services.incident_store import reset_incidents_store
from app.services.response_store import reset_recommendations_store


class TestResponseRecommendationWorkflow(unittest.TestCase):
    def setUp(self):
        reset_incidents_store()
        reset_recommendations_store()

    def tearDown(self):
        reset_recommendations_store()
        reset_incidents_store()

    def test_recommendation_generation_for_critical_verified_incident(self):
        rec = recommend_response(
            ResponseRecommendRequest(
                incident_id="INC-101",
                risk_score=86,
            )
        )
        self.assertEqual(rec.incident_id, "INC-101")
        self.assertEqual(rec.priority, "CRITICAL")
        self.assertEqual(rec.verification_status, "VERIFIED")
        self.assertTrue(rec.eligible_for_approval)
        self.assertTrue(rec.requires_human_approval)
        self.assertTrue(rec.recommended_action)
        self.assertTrue(rec.reason)
        self.assertTrue(len(rec.evidence) >= 4)
        self.assertEqual(rec.confidence, "HIGH")
        self.assertEqual(rec.action_status, "PENDING_APPROVAL")
        self.assertIn("not an official emergency", rec.advisory_disclaimer.lower())

    def test_priority_assignment_rules(self):
        # Low-severity verified incident at a normal street -> LOW priority
        low_inc = submit_incident(
            IncidentCreate(
                incident_type="Minor Curb Puddle",
                description="Shallow puddle along sidewalk edge without any road blockage.",
                location_name="Northgate Ridge Lane",
                severity="LOW",
            )
        )
        verify_incident(low_inc.incident_id)
        low_rec = recommend_response(ResponseRecommendRequest(incident_id=low_inc.incident_id))
        self.assertEqual(low_rec.priority, "LOW")

        # Moderate severity inside an underpass -> elevated to HIGH priority
        underpass_inc = submit_incident(
            IncidentCreate(
                incident_type="Underpass Runoff",
                description="Rainwater pooling along the west lane of the civic underpass.",
                location_name="West Civic Underpass",
                severity="MODERATE",
            )
        )
        verify_incident(underpass_inc.incident_id)
        underpass_rec = recommend_response(
            ResponseRecommendRequest(incident_id=underpass_inc.incident_id)
        )
        self.assertEqual(underpass_rec.priority, "HIGH")

        # Risk score >= 75 elevates priority to CRITICAL
        risk_rec = recommend_response(
            ResponseRecommendRequest(incident_id=low_inc.incident_id, risk_score=82)
        )
        self.assertEqual(risk_rec.priority, "CRITICAL")

    def test_unverified_incident_approval_rejected(self):
        # INC-103 is seeded as UNVERIFIED
        rec = recommend_response(ResponseRecommendRequest(incident_id="INC-103"))
        self.assertEqual(rec.verification_status, "UNVERIFIED")
        self.assertFalse(rec.eligible_for_approval)

        with self.assertRaises(HTTPException) as ctx:
            approve_response(rec.recommendation_id)
        self.assertEqual(ctx.exception.status_code, 400)
        self.assertIn("UNVERIFIED", ctx.exception.detail)

    def test_manual_review_and_duplicate_incident_approval_rejected(self):
        duplicate = submit_incident(
            IncidentCreate(
                incident_type="Underpass Waterlogging",
                description="Rapid runoff accumulation blocking two-way traffic at the underpass.",
                location_name="Sector 4 Civic Underpass",
                severity="CRITICAL",
            )
        )
        verify_result = verify_incident(duplicate.incident_id)
        self.assertEqual(verify_result.verification_status, "MANUAL_REVIEW")

        rec = recommend_response(ResponseRecommendRequest(incident_id=duplicate.incident_id))
        self.assertFalse(rec.eligible_for_approval)
        self.assertIn("MANUAL_REVIEW", rec.approval_block_reason)

        with self.assertRaises(HTTPException) as ctx:
            approve_response(rec.recommendation_id)
        self.assertEqual(ctx.exception.status_code, 400)
        self.assertIn("MANUAL_REVIEW", ctx.exception.detail)

    def test_verified_incident_approval_and_action_status_updates(self):
        rec = recommend_response(ResponseRecommendRequest(incident_id="INC-102"))

        # Cannot transition before approval
        with self.assertRaises(HTTPException) as pre_ctx:
            update_response_action_status(
                rec.recommendation_id,
                ActionStatusUpdateRequest(action_status="IN_PROGRESS"),
            )
        self.assertEqual(pre_ctx.exception.status_code, 400)

        approved = approve_response(
            rec.recommendation_id,
            ResponseDecisionRequest(reviewer_note="Verified and approved by coordinator."),
        )
        self.assertEqual(approved.action_status, "APPROVED")
        self.assertEqual(approved.reviewer_note, "Verified and approved by coordinator.")

        in_progress = update_response_action_status(
            rec.recommendation_id,
            ActionStatusUpdateRequest(action_status="IN_PROGRESS"),
        )
        self.assertEqual(in_progress.action_status, "IN_PROGRESS")

        completed = update_response_action_status(
            rec.recommendation_id,
            ActionStatusUpdateRequest(action_status="COMPLETED"),
        )
        self.assertEqual(completed.action_status, "COMPLETED")

    def test_rejecting_recommendation_workflow(self):
        rec = recommend_response(ResponseRecommendRequest(incident_id="INC-104"))
        rejected = reject_response(
            rec.recommendation_id,
            ResponseDecisionRequest(reviewer_note="Handled locally by facility crew."),
        )
        self.assertEqual(rejected.action_status, "REJECTED")

        # Cannot move rejected recommendation to IN_PROGRESS
        with self.assertRaises(HTTPException) as ctx:
            update_response_action_status(
                rec.recommendation_id,
                ActionStatusUpdateRequest(action_status="IN_PROGRESS"),
            )
        self.assertEqual(ctx.exception.status_code, 400)

        listing = get_recommendations()
        self.assertEqual(listing.count, 1)
        self.assertEqual(listing.recommendations[0].action_status, "REJECTED")


if __name__ == "__main__":
    unittest.main()
