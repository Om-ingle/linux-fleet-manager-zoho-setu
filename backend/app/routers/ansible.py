from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any
from app.services.playbook_runner import submit_playbook, get_run

router = APIRouter()


class RunPlaybookRequest(BaseModel):
    playbook: str
    hosts: List[str]
    extra_vars: Dict[str, Any] = {}


@router.post("/run")
def run_playbook_endpoint(req: RunPlaybookRequest):
    run_id = submit_playbook(None, req.playbook, req.hosts, extra_vars=req.extra_vars)
    return {"run_id": run_id}


@router.get("/runs/{run_id}")
def get_run_endpoint(run_id: int):
    run = get_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    # return a serializable dict
    return {
        "id": run.id,
        "node_id": run.node_id,
        "playbook": run.playbook,
        "hosts": run.hosts,
        "extra_vars": run.extra_vars,
        "status": run.status,
        "rc": run.rc,
        "stdout": run.stdout,
        "stderr": run.stderr,
        "created_at": run.created_at,
        "started_at": run.started_at,
        "finished_at": run.finished_at,
    }
