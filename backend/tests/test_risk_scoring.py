"""Unit tests for the SENTINEL AI flash-flood risk scoring engine and endpoints."""

import sys
import unittest
from pathlib import Path

from pydantic import ValidationError

# Ensure `backend/` is on sys.path whether tests are run from `backend/` or repo root.
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.api.risk import analyze_risk, get_demo_risk_zones
from app.models.risk import RiskAnalysisRequest
from app.risk_analysis.scorer import calculate_flood_risk, classify_risk_level


class TestRiskScoringEngine(unittest.TestCase):
    def test_low_risk_input(self):
        result = calculate_flood_risk(
            rainfall_mm_per_hour=8.0,
            water_level_cm=3.0,
            drainage_condition="good",
            location_type="normal",
        )
        self.assertLessEqual(result["risk_score"], 24)
        self.assertEqual(result["risk_level"], "LOW")
        self.assertEqual(len(result["contributing_factors"]), 4)
        self.assertTrue(result["recommended_action"])

    def test_critical_risk_input(self):
        result = calculate_flood_risk(
            rainfall_mm_per_hour=85.0,
            water_level_cm=50.0,
            drainage_condition="poor",
            location_type="underpass",
        )
        self.assertGreaterEqual(result["risk_score"], 75)
        self.assertLessEqual(result["risk_score"], 100)
        self.assertEqual(result["risk_level"], "CRITICAL")
        self.assertIn("underpass", result["recommended_action"].lower())

    def test_score_never_exceeds_100(self):
        result = calculate_flood_risk(
            rainfall_mm_per_hour=500.0,
            water_level_cm=300.0,
            drainage_condition="poor",
            location_type="underpass",
        )
        self.assertEqual(result["risk_score"], 100)
        self.assertEqual(result["risk_level"], "CRITICAL")

    def test_risk_level_classification_boundaries(self):
        self.assertEqual(classify_risk_level(0), "LOW")
        self.assertEqual(classify_risk_level(24), "LOW")
        self.assertEqual(classify_risk_level(25), "MODERATE")
        self.assertEqual(classify_risk_level(49), "MODERATE")
        self.assertEqual(classify_risk_level(50), "HIGH")
        self.assertEqual(classify_risk_level(74), "HIGH")
        self.assertEqual(classify_risk_level(75), "CRITICAL")
        self.assertEqual(classify_risk_level(100), "CRITICAL")

    def test_validation_rejects_invalid_inputs(self):
        with self.assertRaises(ValueError):
            calculate_flood_risk(-5.0, 10.0, "good", "normal")

        with self.assertRaises(ValidationError):
            RiskAnalysisRequest(
                rainfall_mm_per_hour=20.0,
                water_level_cm=10.0,
                drainage_condition="broken",
                location_type="normal",
            )

    def test_api_handlers_return_expected_structures(self):
        payload = RiskAnalysisRequest(
            rainfall_mm_per_hour=55.0,
            water_level_cm=30.0,
            drainage_condition="moderate",
            location_type="low_lying",
        )
        analysis = analyze_risk(payload)
        self.assertEqual(analysis["risk_level"], "HIGH")

        zones_response = get_demo_risk_zones()
        self.assertTrue(zones_response.is_demo_data)
        self.assertEqual(zones_response.count, 4)
        self.assertTrue(all(zone.is_demo for zone in zones_response.zones))


if __name__ == "__main__":
    unittest.main()
