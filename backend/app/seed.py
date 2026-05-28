"""Seed demo data when database is empty."""
import logging

from sqlalchemy.orm import Session

from app.models import DemandSuggestion, Node, SelfHealRule
from app.services import audit as audit_service
from app.services import demand_response as demand_service

logger = logging.getLogger(__name__)


def seed_if_empty(db: Session) -> None:
    if db.query(Node).count() > 0:
        demand_service.ensure_default_suggestions(db)
        return

    logger.info("Seeding initial fleet data...")
    nodes = [
        ("web-01", "10.0.0.11", "web", "IN-WE", "active"),
        ("web-02", "10.0.0.12", "web", "IN-WE", "active"),
        ("db-01", "10.0.0.21", "db", "IN-WE", "active"),
        ("worker-01", "10.0.0.41", "worker", "IN-SO", "active"),
        ("batch-01", "10.0.0.51", "batch", "IN-WE", "offline"),
    ]
    for hostname, ip, role, region, status in nodes:
        db.add(
            Node(
                hostname=hostname,
                ip_address=ip,
                ssh_user="ops",
                role=role,
                region=region,
                status=status,
            )
        )
    db.commit()

    rules = [
        ("cpu", ">", 90, 10, "restart_service", "nginx"),
        ("disk", ">", 85, 5, "cleanup", "/tmp"),
    ]
    for metric, comp, thresh, dur, action, target in rules:
        db.add(
            SelfHealRule(
                enabled=True,
                metric=metric,
                comparator=comp,
                threshold=thresh,
                duration_min=dur,
                action=action,
                target=target,
            )
        )
    db.commit()

    demand_service.ensure_default_suggestions(db)

    audit_service.log_event(
        db, "system", "fleet-manager", "Fleet manager initialized with seed nodes.", status="ok"
    )
    logger.info("Seed complete: %d nodes", len(nodes))
