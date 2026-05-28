import os
import json
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from typing import List, Dict, Any

from app.database import SessionLocal
from app.models import PlaybookRun
from app.services.ansible import run_playbook, ANSIBLE_ROOT

# Simple thread pool executor for background playbook runs
executor = ThreadPoolExecutor(max_workers=4)


def _update_run(run_id: int, **kwargs):
    db = SessionLocal()
    try:
        run = db.query(PlaybookRun).filter(PlaybookRun.id == run_id).first()
        if not run:
            return
        for k, v in kwargs.items():
            setattr(run, k, v)
        db.add(run)
        db.commit()
    finally:
        db.close()


def _worker(run_id: int, playbook_path: str, hosts: List[str], extra_vars: Dict[str, Any]):
    # mark running
    _update_run(run_id, status="running", started_at=datetime.utcnow())
    # run ansible
    res = run_playbook(playbook_path, hosts, extra_vars=extra_vars)
    now = datetime.utcnow()
    if res.get("rc", 1) == 0:
        status = "success"
    else:
        status = "failed"
    # store outputs
    _update_run(run_id, status=status, rc=res.get("rc"), stdout=res.get("stdout"), stderr=res.get("stderr"), finished_at=now)


def submit_playbook(node_id: int | None, playbook: str, hosts: List[str], extra_vars: Dict[str, Any] = None) -> int:
    if extra_vars is None:
        extra_vars = {}

    db = SessionLocal()
    try:
        # resolve playbook path under the configured ANSIBLE_ROOT directory
        playbook_path = os.path.join(ANSIBLE_ROOT, playbook)
        pr = PlaybookRun(node_id=node_id, playbook=playbook, hosts=hosts, extra_vars=extra_vars, status="queued", created_at=datetime.utcnow())
        db.add(pr)
        db.commit()
        db.refresh(pr)
        run_id = pr.id
    finally:
        db.close()

    # submit to executor
    executor.submit(_worker, run_id, playbook_path, hosts, extra_vars)
    return run_id


def list_runs_for_node(node_id: int):
    db = SessionLocal()
    try:
        runs = db.query(PlaybookRun).filter(PlaybookRun.node_id == node_id).order_by(PlaybookRun.created_at.desc()).all()
        return runs
    finally:
        db.close()


def get_run(run_id: int):
    db = SessionLocal()
    try:
        return db.query(PlaybookRun).filter(PlaybookRun.id == run_id).first()
    finally:
        db.close()
