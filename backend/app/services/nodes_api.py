"""Node serialization for frontend API."""
from datetime import datetime

from app.models import Node
from app.schemas import FleetNodeOut
from app.services.metrics import get_node_metrics, is_node_up
from app.utils import isoformat, map_node_status, node_id_str


def node_to_fleet_out(node: Node) -> FleetNodeOut:
    metrics = get_node_metrics(node)
    status = map_node_status(node.status)
    if not metrics["up"]:
        status = "down"
    elif metrics["cpu"] > 85 or metrics["memory"] > 85:
        status = "warning"

    return FleetNodeOut(
        id=node_id_str(node.id),
        hostname=node.hostname,
        ip=node.ip_address,
        sshUser=node.ssh_user,
        sshPort=node.ssh_port,
        status=status,  # type: ignore[arg-type]
        cpu=metrics["cpu"],
        memory=metrics["memory"],
        disk=metrics["disk"],
        lastSeen=isoformat(node.last_seen),
        role=node.role or "worker",
        region=node.region or "IN-WE",
    )


def sync_node_last_seen(node: Node, up: bool) -> None:
    if up:
        node.last_seen = datetime.utcnow()
        if node.status == "offline":
            node.status = "active"
