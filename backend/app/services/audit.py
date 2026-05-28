"""Audit trail for fleet actions."""
from datetime import datetime
from typing import List, Optional

from sqlalchemy.orm import Session

from app.models import AuditLog
from app.schemas import AuditEventOut
from app.utils import audit_id_str, isoformat, node_id_str


def log_event(
    db: Session,
    actor: str,
    actor_name: str,
    message: str,
    node_id: Optional[int] = None,
    status: str = "ok",
    details: Optional[str] = None,
) -> AuditLog:
    entry = AuditLog(
        timestamp=datetime.utcnow(),
        actor=actor,
        actor_name=actor_name,
        message=message,
        node_id=node_id,
        status=status,
        details=details,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def to_audit_out(entry: AuditLog) -> AuditEventOut:
    return AuditEventOut(
        id=audit_id_str(entry.id),
        at=isoformat(entry.timestamp),
        actor=entry.actor,  # type: ignore[arg-type]
        actorName=entry.actor_name,
        message=entry.message,
        nodeId=node_id_str(entry.node_id) if entry.node_id else None,
        status=entry.status,  # type: ignore[arg-type]
    )


def get_audit_log(db: Session, limit: int = 100) -> List[AuditEventOut]:
    rows = db.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(limit).all()
    return [to_audit_out(r) for r in rows]


def get_node_audit(db: Session, node_id: int, limit: int = 50) -> List[AuditEventOut]:
    rows = (
        db.query(AuditLog)
        .filter(AuditLog.node_id == node_id)
        .order_by(AuditLog.timestamp.desc())
        .limit(limit)
        .all()
    )
    return [to_audit_out(r) for r in rows]


def count_auto_heals_today(db: Session) -> int:
    today = datetime.utcnow().date()
    return (
        db.query(AuditLog)
        .filter(
            AuditLog.actor == "system",
            AuditLog.actor_name == "auto-heal",
            AuditLog.status == "ok",
        )
        .filter(AuditLog.timestamp >= datetime(today.year, today.month, today.day))
        .count()
    )
