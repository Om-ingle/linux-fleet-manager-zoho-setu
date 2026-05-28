import os
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Node
from app.schemas import MessageResponse, PlaybookOut, PlaybookRunRequest
from app.services import audit as audit_service
from app.services.ansible import ANSIBLE_ROOT
from app.services.playbook_runner import submit_playbook
from app.utils import parse_node_id, playbook_id_str

router = APIRouter()

PLAYBOOK_CATALOG = [
    {
        "filename": "restart_nginx.yml",
        "name": "Restart nginx",
        "description": "Graceful reload then full restart if needed.",
    },
    {
        "filename": "clear_logs.yml",
        "name": "Clean logs",
        "description": "Rotate and prune /var/log older than 14 days.",
    },
    {
        "filename": "gather_smart_data.yml",
        "name": "Gather SMART data",
        "description": "Pull SMART attributes from all block devices.",
    },
    {
        "filename": "update_packages.yml",
        "name": "Update packages",
        "description": "Apply security updates only, no reboots.",
    },
]


def _resolve_playbook(playbook_id: str) -> dict:
    for pb in PLAYBOOK_CATALOG:
        if playbook_id_str(pb["filename"]) == playbook_id or pb["filename"] == playbook_id:
            return pb
    raise HTTPException(status_code=404, detail="Playbook not found")


@router.get("/", response_model=List[PlaybookOut])
def list_playbooks():
    return [
        PlaybookOut(
            id=playbook_id_str(pb["filename"]),
            name=pb["name"],
            description=pb["description"],
            filename=pb["filename"],
        )
        for pb in PLAYBOOK_CATALOG
        if os.path.exists(os.path.join(ANSIBLE_ROOT, pb["filename"]))
    ]


@router.post("/{playbook_id}/run", response_model=MessageResponse)
def run_playbook(playbook_id: str, body: PlaybookRunRequest, db: Session = Depends(get_db)):
    pb = _resolve_playbook(playbook_id)
    hosts = []
    for nid in body.node_ids:
        node = db.query(Node).filter(Node.id == parse_node_id(nid)).first()
        if node:
            hosts.append(node.ip_address)
    if not hosts:
        raise HTTPException(status_code=400, detail="No valid nodes selected")
    run_id = submit_playbook(None, pb["filename"], hosts)
    hostnames = ", ".join(
        n.hostname
        for n in db.query(Node).filter(Node.id.in_([parse_node_id(i) for i in body.node_ids])).all()
    )
    audit_service.log_event(
        db, "user", "you", f"Ran {pb['filename']} on {hostnames}.", status="ok"
    )
    return MessageResponse(message=f"Playbook queued (run #{run_id})")
