from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Node
from app.schemas import FleetMetricsOut, FleetNodeOut
from app.services import audit as audit_service
from app.services import metrics as metrics_service
from app.services import predictions as pred_service
from app.services.nodes_api import node_to_fleet_out
from app.utils import parse_node_id

router = APIRouter()


@router.get("/fleet", response_model=FleetMetricsOut)
def fleet_metrics(db: Session = Depends(get_db)):
    nodes = db.query(Node).all()
    fleet = metrics_service.get_fleet_metrics(nodes)
    return FleetMetricsOut(
        total=fleet["total"],
        up=fleet["up"],
        down=fleet["down"],
        criticalPredictions=pred_service.count_critical(db),
        autoHealsToday=audit_service.count_auto_heals_today(db),
    )


@router.get("/node/{node_id}", response_model=FleetNodeOut)
def node_metrics(node_id: str, db: Session = Depends(get_db)):
    node = db.query(Node).filter(Node.id == parse_node_id(node_id)).first()
    if not node:
        raise HTTPException(status_code=404, detail="Node not found")
    return node_to_fleet_out(node)
