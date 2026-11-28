"""Deterministic urban flash-flood risk scoring engine.

NOTE: The thresholds used in this module are illustrative hackathon
demonstration thresholds for prototype decision-support only. They are NOT
official meteorological, hydrological, or emergency management thresholds.
"""

import math

# Illustrative demonstration caps used to normalize continuous inputs to 0-100.
DEMO_RAINFALL_MAX_MM_PER_HR = 100.0
DEMO_WATER_LEVEL_MAX_CM = 60.0

# Transparent factor weights (must sum to 1.0).
FACTOR_WEIGHTS = {
    "rainfall_intensity": 0.40,
    "water_level": 0.30,
    "drainage_condition": 0.20,
    "location_vulnerability": 0.10,
}

# Normalized 0-100 vulnerability scores for categorical inputs.
DRAINAGE_SCORES = {
    "good": 10.0,
    "moderate": 50.0,
    "poor": 100.0,
}

LOCATION_SCORES = {
    "normal": 10.0,
    "low_lying": 60.0,
    "underpass": 100.0,
}

THRESHOLD_DISCLAIMER = (
    "Illustrative hackathon demonstration thresholds only; not official "
    "meteorological or emergency thresholds."
)


def _normalize_numeric(value: float, max_threshold: float, field_name: str) -> float:
    """Validate a non-negative finite number and scale it to 0-100."""
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{field_name} must be a number.")
    if not math.isfinite(value):
        raise ValueError(f"{field_name} must be a finite number.")
    if value < 0:
        raise ValueError(f"{field_name} cannot be negative.")

    scaled = (float(value) / max_threshold) * 100.0
    return round(min(scaled, 100.0), 2)


def classify_risk_level(risk_score: int) -> str:
    """Classify an integer 0-100 risk score into a risk category."""
    if risk_score < 25:
        return "LOW"
    if risk_score < 50:
        return "MODERATE"
    if risk_score < 75:
        return "HIGH"
    return "CRITICAL"


def build_recommended_action(risk_level: str, location_type: str, drainage_condition: str) -> str:
    """Return a cautious, rule-based operational recommendation."""
    if risk_level == "CRITICAL":
        if location_type == "underpass":
            return (
                "Monitor water depth continuously, alert local traffic and emergency "
                "authorities, and restrict underpass access if confirmed on-site."
            )
        return (
            "Escalate to local emergency authorities for field verification, prepare "
            "drainage or pumping support, and advise avoiding affected routes if confirmed."
        )

    if risk_level == "HIGH":
        if location_type == "underpass":
            return (
                "Increase monitoring of the underpass and prepare traffic diversion or "
                "access restriction if water accumulation is confirmed by authorities."
            )
        if drainage_condition == "poor":
            return (
                "Monitor runoff closely, alert municipal crews to inspect blocked storm "
                "drains, and keep low-lying streets under watch."
            )
        return (
            "Monitor rainfall and surface water levels closely and notify local response "
            "teams to verify conditions on the ground."
        )

    if risk_level == "MODERATE":
        return (
            "Maintain active monitoring, inspect nearby storm drains if safe to do so, "
            "and watch for intensifying rainfall."
        )

    return "Maintain routine monitoring; no immediate flood response action required."


def calculate_flood_risk(
    rainfall_mm_per_hour: float,
    water_level_cm: float,
    drainage_condition: str,
    location_type: str,
) -> dict:
    """Calculate an explainable urban flash-flood risk score from 0 to 100."""
    drainage_key = str(drainage_condition).strip().lower()
    location_key = str(location_type).strip().lower()

    if drainage_key not in DRAINAGE_SCORES:
        raise ValueError("drainage_condition must be one of: good, moderate, poor.")
    if location_key not in LOCATION_SCORES:
        raise ValueError("location_type must be one of: normal, low_lying, underpass.")

    rainfall_norm = _normalize_numeric(
        rainfall_mm_per_hour, DEMO_RAINFALL_MAX_MM_PER_HR, "rainfall_mm_per_hour"
    )
    water_norm = _normalize_numeric(
        water_level_cm, DEMO_WATER_LEVEL_MAX_CM, "water_level_cm"
    )
    drainage_norm = DRAINAGE_SCORES[drainage_key]
    location_norm = LOCATION_SCORES[location_key]

    rainfall_points = round(rainfall_norm * FACTOR_WEIGHTS["rainfall_intensity"], 2)
    water_points = round(water_norm * FACTOR_WEIGHTS["water_level"], 2)
    drainage_points = round(drainage_norm * FACTOR_WEIGHTS["drainage_condition"], 2)
    location_points = round(location_norm * FACTOR_WEIGHTS["location_vulnerability"], 2)

    raw_total = rainfall_points + water_points + drainage_points + location_points
    risk_score = max(0, min(100, round(raw_total)))
    risk_level = classify_risk_level(risk_score)

    contributing_factors = [
        {
            "factor": "rainfall_intensity",
            "input_value": f"{float(rainfall_mm_per_hour):.1f} mm/hr",
            "normalized_score": rainfall_norm,
            "weight_percent": 40,
            "weighted_contribution": rainfall_points,
            "explanation": (
                f"Scaled against illustrative {int(DEMO_RAINFALL_MAX_MM_PER_HR)} mm/hr "
                "demo cap."
            ),
        },
        {
            "factor": "water_level",
            "input_value": f"{float(water_level_cm):.1f} cm",
            "normalized_score": water_norm,
            "weight_percent": 30,
            "weighted_contribution": water_points,
            "explanation": (
                f"Scaled against illustrative {int(DEMO_WATER_LEVEL_MAX_CM)} cm "
                "demo cap."
            ),
        },
        {
            "factor": "drainage_condition",
            "input_value": drainage_key,
            "normalized_score": drainage_norm,
            "weight_percent": 20,
            "weighted_contribution": drainage_points,
            "explanation": f"Drainage rated '{drainage_key}' adds {drainage_norm}/100 base risk.",
        },
        {
            "factor": "location_vulnerability",
            "input_value": location_key,
            "normalized_score": location_norm,
            "weight_percent": 10,
            "weighted_contribution": location_points,
            "explanation": f"Location type '{location_key}' adds {location_norm}/100 base risk.",
        },
    ]

    return {
        "risk_score": risk_score,
        "risk_level": risk_level,
        "contributing_factors": contributing_factors,
        "recommended_action": build_recommended_action(
            risk_level, location_key, drainage_key
        ),
        "threshold_disclaimer": THRESHOLD_DISCLAIMER,
    }
