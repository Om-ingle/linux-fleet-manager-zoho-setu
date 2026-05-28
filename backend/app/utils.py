"""Shared helpers for API serialization."""
from datetime import datetime, timezone

from app.models import Node


def node_id_str(db_id: int) -> str:
    return f"node-{db_id}"


def parse_node_id(node_id: str) -> int:
    if node_id.startswith("node-"):
        return int(node_id.replace("node-", ""))
    return int(node_id)


def prediction_id_str(db_id: int) -> str:
    return f"pred-{db_id}"


def parse_prediction_id(pred_id: str) -> int:
    if pred_id.startswith("pred-"):
        return int(pred_id.replace("pred-", ""))
    return int(pred_id)


def audit_id_str(db_id: int) -> str:
    return f"audit-{db_id}"


def rule_id_str(db_id: int) -> str:
    return f"rule-{db_id}"


def demand_id_str(db_id: int) -> str:
    return f"demand-{db_id}"


def playbook_id_str(filename: str) -> str:
    return f"pb-{filename.replace('.yml', '').replace('_', '-')}"


def map_node_status(db_status: str) -> str:
    mapping = {"active": "up", "offline": "down", "maintenance": "warning"}
    return mapping.get(db_status, "down")


def isoformat(dt: datetime | None) -> str:
    if dt is None:
        return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    if dt.tzinfo is None:
        return dt.isoformat() + "Z"
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
