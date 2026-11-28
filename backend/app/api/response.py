"""FastAPI routes for AI-assisted response recommendations and human approval."""

from typing import Optional
from fastapi import APIRouter, HTTPException

from app.models.response import (
    ActionStatusUpdateRequest,
    ResponseDecisionRequest,
    ResponseRecommendation,
    ResponseRecommendationListResponse,
    ResponseRecommendRequest,
)
from app.services.response_store import (
    RESPONSE_MEMORY_NOTE,
    approve_recommendation,
    create_recommendation,
    list_recommendations,
    reject_recommendation,
    update_recommendation_status,
)

router = APIRouter(prefix="/api/response", tags=["Response Recommendations"])


@router.get("", response_model=ResponseRecommendationListResponse)
def get_recommendations():
    """List stored response recommendations and their current approval/action statuses."""
    items = list_recommendations()
    return ResponseRecommendationListResponse(
        persistence_mode="in_memory",
        note=RESPONSE_MEMORY_NOTE,
        count=len(items),
        recommendations=items,
    )


@router.post("/recommend", response_model=ResponseRecommendation)
def recommend_response(payload: ResponseRecommendRequest):
    """Generate a deterministic response recommendation for an existing incident."""
    try:
        return create_recommendation(payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/{recommendation_id}/approve", response_model=ResponseRecommendation)
def approve_response(
    recommendation_id: str,
    payload: Optional[ResponseDecisionRequest] = None,
):
    """Approve a pending response recommendation (verified incidents only)."""
    note = payload.reviewer_note if payload else None
    try:
        return approve_recommendation(recommendation_id, reviewer_note=note)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/{recommendation_id}/reject", response_model=ResponseRecommendation)
def reject_response(
    recommendation_id: str,
    payload: Optional[ResponseDecisionRequest] = None,
):
    """Reject a pending response recommendation."""
    note = payload.reviewer_note if payload else None
    try:
        return reject_recommendation(recommendation_id, reviewer_note=note)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.patch("/{recommendation_id}/status", response_model=ResponseRecommendation)
def update_response_action_status(
    recommendation_id: str,
    payload: ActionStatusUpdateRequest,
):
    """Update the execution status of an approved recommendation."""
    try:
        return update_recommendation_status(
            recommendation_id, new_status=payload.action_status, note=payload.note
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
