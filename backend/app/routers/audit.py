from typing import List

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import AuditEventOut
from app.services import audit as audit_service
from app.utils import parse_node_id

router = APIRouter()


@router.get("/", response_model=List[AuditEventOut])
def list_audit(limit: int = Query(100, ge=1, le=500), db: Session = Depends(get_db)):
    return audit_service.get_audit_log(db, limit=limit)


@router.get("/node/{node_id}", response_model=List[AuditEventOut])
def node_audit(node_id: str, limit: int = Query(50), db: Session = Depends(get_db)):
    return audit_service.get_node_audit(db, parse_node_id(node_id), limit=limit)
