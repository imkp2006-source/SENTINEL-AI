"""Deterministic incident verification module for SENTINEL AI.

Evaluates citizen flood reports using rule-based completeness checks,
suspicious-pattern detection, and cross-incident duplicate comparison.
Original report fields are never overwritten, and unusual reports are
not automatically rejected as false.
"""

from datetime import datetime, timezone
from difflib import SequenceMatcher
import math
import re

from app.models.incident import (
    Incident,
    IncidentVerificationResponse,
)

PLACEHOLDER_TERMS = {
    "test",
    "testing",
    "na",
    "n/a",
    "none",
    "unknown",
    "asdf",
    "qwerty",
    "xxx",
    "idk",
    "sample",
    "dummy",
    "tbd",
}

STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "at",
    "by",
    "for",
    "from",
    "in",
    "is",
    "near",
    "of",
    "on",
    "the",
    "to",
    "with",
}

SUSPICIOUS_PHRASES = (
    "test report",
    "just testing",
    "ignore this",
    "fake report",
    "prank",
)

MINIMAL_WATER_PHRASES = (
    "no water",
    "completely dry",
    "false alarm",
    "no flooding",
)


def _clean_text(text: str) -> str:
    """Normalize text by removing sample prefixes, punctuation, and extra spaces."""
    cleaned = re.sub(r"\[sample\]", " ", str(text or ""), flags=re.IGNORECASE)
    cleaned = re.sub(r"[^a-z0-9\s]", " ", cleaned.lower())
    return re.sub(r"\s+", " ", cleaned).strip()


def _tokenize(text: str) -> set[str]:
    """Split cleaned text into meaningful non-stopword tokens."""
    tokens = _clean_text(text).split()
    return {tok for tok in tokens if tok not in STOPWORDS and len(tok) > 1}


def _text_similarity(text_a: str, text_b: str) -> float:
    """Compute a deterministic 0-1 similarity score combining tokens and sequence ratio."""
    clean_a = _clean_text(text_a)
    clean_b = _clean_text(text_b)
    if not clean_a or not clean_b:
        return 0.0

    tokens_a = _tokenize(clean_a)
    tokens_b = _tokenize(clean_b)

    jaccard = 0.0
    if tokens_a and tokens_b:
        jaccard = len(tokens_a & tokens_b) / len(tokens_a | tokens_b)

    seq_ratio = SequenceMatcher(None, clean_a, clean_b).ratio()
    return max(jaccard, seq_ratio * 0.95 if jaccard == 0 else (jaccard + seq_ratio) / 2.0)


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate approximate distance in kilometers between two WGS84 points."""
    radius_km = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(d_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    )
    return 2 * radius_km * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _find_related_duplicates(target: Incident, existing_incidents: list[Incident]) -> list[str]:
    """Return IDs of existing incidents that look like possible duplicates."""
    related_ids: list[str] = []

    for other in existing_incidents:
        if other.incident_id == target.incident_id:
            continue

        loc_sim = _text_similarity(target.location_name, other.location_name)
        type_sim = _text_similarity(target.incident_type, other.incident_type)
        desc_sim = _text_similarity(target.description, other.description)

        weighted_sim = 0.45 * loc_sim + 0.35 * type_sim + 0.20 * desc_sim

        coords_close = False
        if (
            target.latitude is not None
            and target.longitude is not None
            and other.latitude is not None
            and other.longitude is not None
        ):
            distance_km = _haversine_km(
                target.latitude, target.longitude, other.latitude, other.longitude
            )
            coords_close = distance_km <= 0.35

        is_possible_duplicate = (
            (loc_sim >= 0.60 and (type_sim >= 0.55 or desc_sim >= 0.45))
            or weighted_sim >= 0.62
            or (coords_close and (type_sim >= 0.50 or desc_sim >= 0.40))
        )

        if is_possible_duplicate:
            related_ids.append(other.incident_id)

    return related_ids


def verify_incident_report(
    target: Incident, existing_incidents: list[Incident]
) -> IncidentVerificationResponse:
    """Run deterministic verification checks on an incident without altering its original data."""
    checks_passed: list[str] = []
    incomplete_flags: list[str] = []
    suspicious_flags: list[str] = []

    clean_type = _clean_text(target.incident_type)
    clean_location = _clean_text(target.location_name)
    clean_desc = _clean_text(target.description)
    desc_words = clean_desc.split()

    # 1. Completeness checks
    if len(clean_type) < 4 or clean_type in PLACEHOLDER_TERMS:
        incomplete_flags.append("Incident type is too short or uses a placeholder.")

    if len(clean_location) < 4 or clean_location in PLACEHOLDER_TERMS:
        incomplete_flags.append("Location name is too vague or uses a placeholder.")

    if len(clean_desc) < 15 or len(desc_words) < 3 or clean_desc in PLACEHOLDER_TERMS:
        incomplete_flags.append(
            "Description needs at least 15 characters and 3 meaningful words."
        )

    if (target.latitude is None) != (target.longitude is None):
        incomplete_flags.append(
            "Only one coordinate (latitude or longitude) was provided."
        )

    if not incomplete_flags:
        checks_passed.append("Required incident details and structure look complete.")

    # 2. Suspicious or contradictory pattern checks (never penalize merely unusual reports)
    combined_lower = f"{target.incident_type} {target.location_name} {target.description}".lower()
    if any(phrase in combined_lower for phrase in SUSPICIOUS_PHRASES):
        suspicious_flags.append("Report contains test or non-emergency phrasing.")

    if re.search(r"(.)\1{4,}", combined_lower):
        suspicious_flags.append("Report text contains repeated characters requiring review.")

    if target.severity in ("HIGH", "CRITICAL") and any(
        phrase in combined_lower for phrase in MINIMAL_WATER_PHRASES
    ):
        suspicious_flags.append(
            "Reported high/critical severity conflicts with description text."
        )

    if not suspicious_flags:
        checks_passed.append("No contradictory or spam indicators detected.")

    # 3. Cross-incident comparison for possible duplicates
    related_ids = _find_related_duplicates(target, existing_incidents)
    if not related_ids:
        checks_passed.append("No duplicate incidents found in current records.")

    all_flags = incomplete_flags + suspicious_flags

    # 4. Determine verification status & clear explanation
    if incomplete_flags:
        verification_status = "MANUAL_REVIEW"
        verification_outcome = "INCOMPLETE_REPORT"
        explanation = (
            "Flagged for manual review because required details appear incomplete: "
            + " ".join(incomplete_flags)
        )
    elif suspicious_flags:
        verification_status = "MANUAL_REVIEW"
        verification_outcome = "MANUAL_REVIEW_REQUIRED"
        explanation = (
            "Flagged for manual review due to suspicious or conflicting signals: "
            + " ".join(suspicious_flags)
        )
    elif related_ids:
        verification_status = "MANUAL_REVIEW"
        verification_outcome = "POSSIBLE_DUPLICATE"
        explanation = (
            f"Possible duplicate of existing incident(s): {', '.join(related_ids)}. "
            "Flagged for manual review rather than auto-rejected."
        )
    else:
        verification_status = "VERIFIED"
        verification_outcome = "VERIFIED"
        explanation = (
            "All deterministic checks passed: required details are complete, no "
            "contradictions detected, and no matching duplicates were found."
        )

    updated_incident = target.model_copy(
        update={
            "status": verification_status,
            "verification_outcome": verification_outcome,
            "verification_explanation": explanation,
            "verification_flags": all_flags,
            "related_incident_ids": related_ids,
            "verified_at": datetime.now(timezone.utc).isoformat(),
        }
    )

    return IncidentVerificationResponse(
        incident_id=target.incident_id,
        verification_status=verification_status,
        verification_outcome=verification_outcome,
        explanation=explanation,
        related_incident_ids=related_ids,
        checks_passed=checks_passed,
        flags=all_flags,
        incident=updated_incident,
    )
