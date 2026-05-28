from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Node
from app.schemas import MessageResponse, PredictionOut
from app.services import predictions as pred_service
from app.services.background_jobs import background_jobs_enabled
from app.utils import parse_prediction_id

router = APIRouter()


@router.get("/", response_model=List[PredictionOut])
def list_predictions(
    severity: Optional[str] = Query(None),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    # Background scheduler handles scans; avoid duplicate work on every page load.
    if not background_jobs_enabled():
        pred_service.scan_fleet(db)
    return pred_service.get_predictions(db, severity=severity, limit=limit)


@router.get("/{prediction_id}", response_model=PredictionOut)
def get_prediction(prediction_id: str, db: Session = Depends(get_db)):
    out = pred_service.get_prediction(db, parse_prediction_id(prediction_id))
    if not out:
        raise HTTPException(status_code=404, detail="Prediction not found")
    return out


@router.post("/{prediction_id}/auto-heal", response_model=MessageResponse)
def auto_heal(prediction_id: str, db: Session = Depends(get_db)):
    ok = pred_service.auto_heal_prediction(db, parse_prediction_id(prediction_id))
    if not ok:
        raise HTTPException(status_code=404, detail="Prediction not found")
    return MessageResponse(message="Auto-heal triggered")


@router.post("/{prediction_id}/dismiss", response_model=MessageResponse)
def dismiss(prediction_id: str, db: Session = Depends(get_db)):
    ok = pred_service.dismiss_prediction(db, parse_prediction_id(prediction_id))
    if not ok:
        raise HTTPException(status_code=404, detail="Prediction not found")
    return MessageResponse(message="Prediction dismissed")
