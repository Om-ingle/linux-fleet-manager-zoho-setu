from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from pydantic import BaseModel
from datetime import datetime
from app.database import get_db
from app.models import Node
from app.services.prometheus import add_node_to_prometheus, remove_node_from_prometheus

router = APIRouter()

class NodeCreate(BaseModel):
    hostname: str
    ip_address: str
    ssh_user: str = "root"
    ssh_port: int = 22

class NodeResponse(BaseModel):
    id: int
    hostname: str
    ip_address: str
    ssh_user: str
    status: str
    created_at: datetime
    last_seen: datetime

@router.post("/", response_model=NodeResponse)
def create_node(node: NodeCreate, db: Session = Depends(get_db)):
    # Check if node already exists
    existing = db.query(Node).filter(Node.hostname == node.hostname).first()
    if existing:
        raise HTTPException(status_code=400, detail="Node already exists")
    
    db_node = Node(**node.dict())
    db.add(db_node)
    db.commit()
    db.refresh(db_node)
    
    # Add to Prometheus configuration
    add_node_to_prometheus(node.hostname, node.ip_address)
    
    return db_node

@router.get("/", response_model=List[NodeResponse])
def list_nodes(db: Session = Depends(get_db)):
    return db.query(Node).all()

@router.delete("/{node_id}")
def delete_node(node_id: int, db: Session = Depends(get_db)):
    node = db.query(Node).filter(Node.id == node_id).first()
    if not node:
        raise HTTPException(status_code=404, detail="Node not found")
    
    # Remove from Prometheus
    remove_node_from_prometheus(node.hostname)
    
    db.delete(node)
    db.commit()
    return {"message": "Node deleted"}