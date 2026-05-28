"""Demand response API endpoints."""
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import DemandSuggestionOut
from app.services import demand_response as dr_service
from app.utils import isoformat

router = APIRouter()


class ScheduleRequest(BaseModel):
    scheduled_time: str  # ISO format datetime


class DemandResponseStats(BaseModel):
    total_suggestions: int
    pending: int
    accepted: int
    dismissed: int
    scheduled: int
    total_potential_savings_kg: float
    accepted_savings_kg: float


@router.get("/suggestions", response_model=List[DemandSuggestionOut])
def list_suggestions(status: Optional[str] = None, db: Session = Depends(get_db)):
    """Get all demand response suggestions."""
    return dr_service.get_suggestions(db, status=status)


@router.post("/suggestions/generate", response_model=List[DemandSuggestionOut])
def generate_suggestions(db: Session = Depends(get_db)):
    """Generate new demand response suggestions."""
    return dr_service.generate_suggestions(db)


@router.post("/suggestions/{suggestion_id}/accept", response_model=DemandSuggestionOut)
def accept_suggestion(
    suggestion_id: int,
    schedule: Optional[ScheduleRequest] = None,
    db: Session = Depends(get_db),
):
    """Accept a demand response suggestion."""
    scheduled_time = schedule.scheduled_time if schedule else None
    result = dr_service.accept_suggestion(db, suggestion_id, scheduled_time)
    if not result:
        raise HTTPException(status_code=404, detail="Suggestion not found")
    return result


@router.post("/suggestions/{suggestion_id}/dismiss", response_model=DemandSuggestionOut)
def dismiss_suggestion(suggestion_id: int, db: Session = Depends(get_db)):
    """Dismiss a demand response suggestion."""
    result = dr_service.dismiss_suggestion(db, suggestion_id)
    if not result:
        raise HTTPException(status_code=404, detail="Suggestion not found")
    return result


@router.post("/suggestions/{suggestion_id}/schedule", response_model=DemandSuggestionOut)
def schedule_suggestion(
    suggestion_id: int,
    schedule: ScheduleRequest,
    db: Session = Depends(get_db),
):
    """Schedule a demand response suggestion for later."""
    result = dr_service.schedule_suggestion(db, suggestion_id, schedule.scheduled_time)
    if not result:
        raise HTTPException(status_code=404, detail="Suggestion not found")
    return result


@router.get("/stats", response_model=DemandResponseStats)
def get_stats(db: Session = Depends(get_db)):
    """Get demand response statistics."""
    stats = dr_service.get_demand_response_stats(db)
    return DemandResponseStats(**stats)
