import logging
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Node
from app.schemas import FleetNodeOut, MessageResponse, NodeCreate
from app.services import audit as audit_service
from app.services.nodes_api import node_to_fleet_out
from app.services.playbook_runner import get_run, list_runs_for_node, submit_playbook
from app.services.prometheus import (
    add_node_to_prometheus,
    remove_node_from_prometheus,
    sync_prometheus_from_nodes,
)
from app.utils import parse_node_id

logger = logging.getLogger(__name__)
router = APIRouter()


def _register_prometheus(hostname: str, ip: str) -> tuple[bool, str]:
    try:
        return add_node_to_prometheus(hostname, ip)
    except Exception as exc:
        logger.exception("Prometheus register error for %s", hostname)
        return False, str(exc)


def _unregister_prometheus(hostname: str, ip: str) -> tuple[bool, str]:
    try:
        return remove_node_from_prometheus(hostname, ip)
    except Exception as exc:
        logger.exception("Prometheus unregister error for %s", hostname)
        return False, str(exc)


class PlaybookRunBody(BaseModel):
    playbook: str
    extra_vars: dict | None = None


class StatusUpdate(BaseModel):
    status: str


@router.get("/", response_model=List[FleetNodeOut])
def list_nodes(db: Session = Depends(get_db)):
    from datetime import datetime
    from app.services.nodes_api import sync_node_last_seen
    from app.services.metrics import is_node_up
    
    nodes = db.query(Node).all()
    result = []
    for node in nodes:
        # Update lastSeen if node is currently up
        if is_node_up(node):
            node.last_seen = datetime.utcnow()
            db.add(node)
        result.append(node_to_fleet_out(node))
    db.commit()
    return result


@router.post("/", response_model=FleetNodeOut, status_code=201)
def create_node(node: NodeCreate, db: Session = Depends(get_db)):
    ip = node.ip
    existing = db.query(Node).filter(Node.hostname == node.hostname).first()
    if existing:
        raise HTTPException(status_code=400, detail="Node already exists")
    db_node = Node(
        hostname=node.hostname,
        ip_address=ip,
        ssh_user=node.ssh_user,
        ssh_port=node.ssh_port,
        role=node.role,
        region=node.region,
        status="active",
    )
    db.add(db_node)
    db.commit()
    db.refresh(db_node)
    prom_ok, prom_msg = _register_prometheus(node.hostname, ip)
    if not prom_ok:
        logger.warning("Prometheus register failed for %s: %s", node.hostname, prom_msg)
    audit_service.log_event(
        db, "user", "you", f"Added node {db_node.hostname}.", node_id=db_node.id
    )
    return node_to_fleet_out(db_node)


@router.post("/sync-prometheus")
def sync_prometheus_endpoint(db: Session = Depends(get_db)):
    """Rebuild Prometheus scrape targets from all DB nodes (+ static extras)."""
    fleet_nodes = db.query(Node).all()
    ok, targets, msg = sync_prometheus_from_nodes(fleet_nodes)
    if not ok:
        raise HTTPException(status_code=502, detail=f"Prometheus reload failed: {msg}")
    return {"status": "ok", "targets": targets, "reload": msg}


@router.get("/{node_id}", response_model=FleetNodeOut)
def get_node(node_id: str, db: Session = Depends(get_db)):
    node = db.query(Node).filter(Node.id == parse_node_id(node_id)).first()
    if not node:
        raise HTTPException(status_code=404, detail="Node not found")
    return node_to_fleet_out(node)


@router.delete("/{node_id}", response_model=MessageResponse)
def delete_node(node_id: str, db: Session = Depends(get_db)):
    nid = parse_node_id(node_id)
    node = db.query(Node).filter(Node.id == nid).first()
    if not node:
        raise HTTPException(status_code=404, detail="Node not found")
    hostname = node.hostname
    prom_ok, prom_msg = _unregister_prometheus(node.hostname, node.ip_address)
    if not prom_ok:
        logger.warning("Prometheus remove failed for %s: %s", hostname, prom_msg)
    db.delete(node)
    db.commit()
    audit_service.log_event(db, "user", "you", f"Removed node {hostname}.")
    return MessageResponse(message="Node deleted")


@router.post("/{node_id}/restart", response_model=MessageResponse)
def restart_node(node_id: str, db: Session = Depends(get_db)):
    node = db.query(Node).filter(Node.id == parse_node_id(node_id)).first()
    if not node:
        raise HTTPException(status_code=404, detail="Node not found")
    node.status = "active"
    db.commit()
    audit_service.log_event(
        db, "user", "you", f"Restarted {node.hostname}.", node_id=node.id
    )
    return MessageResponse(message="Restart initiated")


@router.patch("/{node_id}/status", response_model=FleetNodeOut)
def update_node_status(node_id: str, payload: StatusUpdate, db: Session = Depends(get_db)):
    node = db.query(Node).filter(Node.id == parse_node_id(node_id)).first()
    if not node:
        raise HTTPException(status_code=404, detail="Node not found")
    status_map = {"up": "active", "down": "offline", "warning": "maintenance"}
    node.status = status_map.get(payload.status, payload.status)
    db.commit()
    db.refresh(node)
    return node_to_fleet_out(node)


@router.post("/{node_id}/playbook")
def run_playbook_on_node(node_id: str, payload: PlaybookRunBody, db: Session = Depends(get_db)):
    node = db.query(Node).filter(Node.id == parse_node_id(node_id)).first()
    if not node:
        raise HTTPException(status_code=404, detail="Node not found")
    run_id = submit_playbook(node.id, payload.playbook, [node.ip_address], extra_vars=payload.extra_vars or {})
    audit_service.log_event(
        db, "user", "you", f"Ran {payload.playbook} on {node.hostname}.", node_id=node.id
    )
    return {"run_id": run_id}


@router.get("/{node_id}/runs")
def node_runs(node_id: str, db: Session = Depends(get_db)):
    node = db.query(Node).filter(Node.id == parse_node_id(node_id)).first()
    if not node:
        raise HTTPException(status_code=404, detail="Node not found")
    runs = list_runs_for_node(node.id)
    return [
        {
            "id": r.id,
            "playbook": r.playbook,
            "hosts": r.hosts,
            "status": r.status,
            "rc": r.rc,
            "created_at": r.created_at,
            "started_at": r.started_at,
            "finished_at": r.finished_at,
        }
        for r in runs
    ]


@router.get("/runs/{run_id}")
def get_run_endpoint(run_id: int):
    r = get_run(run_id)
    if not r:
        raise HTTPException(status_code=404, detail="Run not found")
    return {
        "id": r.id,
        "node_id": r.node_id,
        "playbook": r.playbook,
        "hosts": r.hosts,
        "extra_vars": r.extra_vars,
        "status": r.status,
        "rc": r.rc,
        "stdout": r.stdout,
        "stderr": r.stderr,
        "created_at": r.created_at,
        "started_at": r.started_at,
        "finished_at": r.finished_at,
    }


@router.get("/{node_id}/metrics")
def node_metrics_links(node_id: str, db: Session = Depends(get_db)):
    node = db.query(Node).filter(Node.id == parse_node_id(node_id)).first()
    if not node:
        raise HTTPException(status_code=404, detail="Node not found")
    from app.services.prometheus import scrape_target

    prometheus_target = scrape_target(node.hostname, node.ip_address)
    return {
        "prometheus_target": prometheus_target,
        "prometheus_graph": f"http://localhost:9090/graph?g0.expr=up{{instance%3D%22{prometheus_target}%22}}",
        "grafana_url": "http://localhost:3001",
    }


@router.get("/{node_id}/audit")
def node_audit(node_id: str, db: Session = Depends(get_db)):
    from app.services import audit as audit_service

    node = db.query(Node).filter(Node.id == parse_node_id(node_id)).first()
    if not node:
        raise HTTPException(status_code=404, detail="Node not found")
    return audit_service.get_node_audit(db, node.id)
