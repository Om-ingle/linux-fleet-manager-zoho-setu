"""Lightweight SQLite migrations for schema changes."""
import logging

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine

logger = logging.getLogger(__name__)

NODE_COLUMNS = {
    "role": "VARCHAR DEFAULT 'worker'",
    "region": "VARCHAR DEFAULT 'IN-WE'",
}


def _table_exists(engine: Engine, table: str) -> bool:
    return table in inspect(engine).get_table_names()


def _column_names(engine: Engine, table: str) -> set[str]:
    if not _table_exists(engine, table):
        return set()
    return {c["name"] for c in inspect(engine).get_columns(table)}


def migrate_schema(engine: Engine) -> None:
    with engine.begin() as conn:
        if _table_exists(engine, "nodes"):
            existing = _column_names(engine, "nodes")
            for col, typedef in NODE_COLUMNS.items():
                if col not in existing:
                    conn.execute(text(f"ALTER TABLE nodes ADD COLUMN {col} {typedef}"))
                    logger.info("Added column nodes.%s", col)

        # Create node_power_profiles table if it doesn't exist
        if not _table_exists(engine, "node_power_profiles"):
            conn.execute(text("""
                CREATE TABLE node_power_profiles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    node_id INTEGER NOT NULL UNIQUE,
                    cpu_cores INTEGER NOT NULL DEFAULT 4,
                    cpu_tdp FLOAT NOT NULL DEFAULT 95.0,
                    ram_gb INTEGER NOT NULL DEFAULT 16,
                    ram_tdp FLOAT NOT NULL DEFAULT 10.0,
                    disk_gb INTEGER NOT NULL DEFAULT 500,
                    disk_tdp FLOAT NOT NULL DEFAULT 5.0,
                    base_power_watts FLOAT NOT NULL DEFAULT 15.0,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (node_id) REFERENCES nodes(id)
                )
            """))
            logger.info("Created table node_power_profiles")

        # Create grid_intensity_cache table if it doesn't exist
        if not _table_exists(engine, "grid_intensity_cache"):
            conn.execute(text("""
                CREATE TABLE grid_intensity_cache (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    region VARCHAR NOT NULL UNIQUE,
                    intensity INTEGER NOT NULL,
                    cached_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    expires_at DATETIME NOT NULL
                )
            """))
            conn.execute(text("CREATE INDEX idx_grid_intensity_region ON grid_intensity_cache(region)"))
            logger.info("Created table grid_intensity_cache")

        # Create carbon_recommendations table if it doesn't exist
        if not _table_exists(engine, "carbon_recommendations"):
            conn.execute(text("""
                CREATE TABLE carbon_recommendations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title VARCHAR NOT NULL,
                    description TEXT NOT NULL,
                    recommendation_type VARCHAR NOT NULL,
                    potential_savings_kg FLOAT NOT NULL,
                    status VARCHAR NOT NULL DEFAULT 'pending',
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    accepted_at DATETIME,
                    rejected_at DATETIME
                )
            """))
            logger.info("Created table carbon_recommendations")

        # Create rule_execution_history table if it doesn't exist
        if not _table_exists(engine, "rule_execution_history"):
            conn.execute(text("""
                CREATE TABLE rule_execution_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    rule_id INTEGER NOT NULL,
                    node_id INTEGER NOT NULL,
                    timestamp DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    metric_value FLOAT NOT NULL,
                    action_taken VARCHAR NOT NULL,
                    success BOOLEAN NOT NULL,
                    error_message TEXT,
                    before_value FLOAT,
                    after_value FLOAT,
                    improvement_percent FLOAT,
                    FOREIGN KEY (rule_id) REFERENCES self_heal_rules(id),
                    FOREIGN KEY (node_id) REFERENCES nodes(id)
                )
            """))
            conn.execute(text("CREATE INDEX idx_rule_execution_rule_id ON rule_execution_history(rule_id)"))
            conn.execute(text("CREATE INDEX idx_rule_execution_node_id ON rule_execution_history(node_id)"))
            conn.execute(text("CREATE INDEX idx_rule_execution_timestamp ON rule_execution_history(timestamp)"))
            logger.info("Created table rule_execution_history")

        # Create rule_templates table if it doesn't exist
        if not _table_exists(engine, "rule_templates"):
            conn.execute(text("""
                CREATE TABLE rule_templates (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name VARCHAR NOT NULL UNIQUE,
                    description TEXT NOT NULL,
                    metric VARCHAR NOT NULL,
                    comparator VARCHAR NOT NULL,
                    threshold FLOAT NOT NULL,
                    action VARCHAR NOT NULL,
                    target VARCHAR NOT NULL,
                    category VARCHAR NOT NULL,
                    duration_min INTEGER NOT NULL DEFAULT 5,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """))
            logger.info("Created table rule_templates")

        # Pre-populate with common templates (check if empty first)
        existing_count = conn.execute(text("SELECT COUNT(*) FROM rule_templates")).scalar()
        if existing_count == 0:
            templates = [
                ("High CPU Usage", "Restart service when CPU exceeds 75%", "cpu", ">", 75.0, "restart_service", "nginx", "performance", 5),
                ("High Memory Usage", "Clear logs when memory exceeds 85%", "memory", ">", 85.0, "cleanup", "logs", "performance", 5),
                ("High Disk Usage", "Alert when disk exceeds 80%", "disk", ">", 80.0, "notify", "admin", "storage", 5),
                ("CPU Spike", "Restart service on sudden CPU spike", "cpu", ">", 90.0, "restart_service", "nginx", "performance", 5),
                ("Memory Leak", "Restart service on sustained high memory", "memory", ">", 90.0, "restart_service", "app", "performance", 5),
                ("Disk Full Warning", "Alert when disk exceeds 90%", "disk", ">", 90.0, "notify", "admin", "storage", 5),
                ("Low Disk Space", "Cleanup old files when disk exceeds 85%", "disk", ">", 85.0, "cleanup", "old_files", "storage", 5),
                ("CPU Throttle", "Throttle resources on high CPU", "cpu", ">", 80.0, "throttle", "cpu", "performance", 5),
                ("Memory Pressure", "Scale down on high memory", "memory", ">", 80.0, "scale_down", "memory", "performance", 5),
                ("Disk Pressure", "Scale down on high disk", "disk", ">", 75.0, "scale_down", "disk", "storage", 5),
            ]
            for name, desc, metric, comp, threshold, action, target, category, duration_min in templates:
                conn.execute(text("""
                    INSERT INTO rule_templates (name, description, metric, comparator, threshold, action, target, category, duration_min)
                    VALUES (:name, :desc, :metric, :comp, :threshold, :action, :target, :category, :duration_min)
                """), {
                    "name": name,
                    "desc": desc,
                    "metric": metric,
                    "comp": comp,
                    "threshold": threshold,
                    "action": action,
                    "target": target,
                    "category": category,
                    "duration_min": duration_min,
                })
            logger.info("Pre-populated rule_templates with 10 common templates")

    logger.info("Schema migration complete")
