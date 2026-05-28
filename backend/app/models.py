from datetime import datetime

from sqlalchemy import JSON, Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database import Base


class Node(Base):
    __tablename__ = "nodes"

    id = Column(Integer, primary_key=True, index=True)
    hostname = Column(String, unique=True, nullable=False)
    ip_address = Column(String, nullable=False)
    ssh_user = Column(String, default="ops")
    ssh_port = Column(Integer, default=22)
    role = Column(String, default="worker")
    region = Column(String, default="IN-WE")
    status = Column(String, default="active")  # active, offline, maintenance
    created_at = Column(DateTime, default=datetime.utcnow)
    last_seen = Column(DateTime, default=datetime.utcnow)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    is_admin = Column(Boolean, default=False)


class PlaybookRun(Base):
    __tablename__ = "playbook_runs"

    id = Column(Integer, primary_key=True, index=True)
    node_id = Column(Integer, ForeignKey("nodes.id"), nullable=True)
    playbook = Column(String, nullable=False)
    hosts = Column(JSON, nullable=False)
    extra_vars = Column(JSON, nullable=True)
    status = Column(String, default="queued")
    rc = Column(Integer, nullable=True)
    stdout = Column(Text, nullable=True)
    stderr = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    started_at = Column(DateTime, nullable=True)
    finished_at = Column(DateTime, nullable=True)


class BackgroundJobRun(Base):
    __tablename__ = "background_job_runs"

    id = Column(Integer, primary_key=True, index=True)
    job_name = Column(String, nullable=False, index=True)
    status = Column(String, nullable=False, default="queued")
    triggered_by = Column(String, nullable=False, default="scheduler")
    started_at = Column(DateTime, nullable=True)
    finished_at = Column(DateTime, nullable=True)
    duration_seconds = Column(Float, nullable=True)
    result = Column(JSON, nullable=True)
    error = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class Prediction(Base):
    __tablename__ = "predictions"

    id = Column(Integer, primary_key=True, index=True)
    node_id = Column(Integer, ForeignKey("nodes.id"), nullable=False)
    hostname = Column(String, nullable=False)
    title = Column(String, nullable=False)
    detail = Column(Text, default="")
    severity = Column(String, nullable=False)
    confidence = Column(Float, nullable=False)
    eta_hours = Column(Integer, default=48)
    metric = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    dismissed_at = Column(DateTime, nullable=True)

    history = relationship("PredictionHistory", back_populates="prediction", cascade="all, delete-orphan")


class PredictionHistory(Base):
    __tablename__ = "prediction_history"

    id = Column(Integer, primary_key=True, index=True)
    prediction_id = Column(Integer, ForeignKey("predictions.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    score = Column(Float, nullable=False)

    prediction = relationship("Prediction", back_populates="history")


class CarbonData(Base):
    __tablename__ = "carbon_data"

    id = Column(Integer, primary_key=True, index=True)
    node_id = Column(Integer, ForeignKey("nodes.id"), nullable=True)
    timestamp = Column(DateTime, nullable=False, index=True)
    kg_co2 = Column(Float, nullable=False)
    power_watts = Column(Float, nullable=True)
    grid_intensity = Column(Integer, nullable=True)
    region = Column(String, default="IN-WE")


class AuditLog(Base):
    __tablename__ = "audit_log"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, nullable=False, index=True)
    actor = Column(String, nullable=False)
    actor_name = Column(String, nullable=False)
    message = Column(Text, nullable=False)
    node_id = Column(Integer, ForeignKey("nodes.id"), nullable=True)
    status = Column(String, nullable=False, default="ok")
    details = Column(Text, nullable=True)


class SelfHealRule(Base):
    __tablename__ = "self_heal_rules"

    id = Column(Integer, primary_key=True, index=True)
    enabled = Column(Boolean, default=True)
    metric = Column(String, nullable=False)
    comparator = Column(String, nullable=False)
    threshold = Column(Float, nullable=False)
    duration_min = Column(Integer, nullable=False)
    action = Column(String, nullable=False)
    target = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_triggered = Column(DateTime, nullable=True)


class DemandSuggestion(Base):
    __tablename__ = "demand_suggestions"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    detail = Column(Text, default="")
    savings_kg = Column(Float, nullable=False)
    status = Column(String, nullable=False, default="pending")
    scheduled_time = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class NodePowerProfile(Base):
    __tablename__ = "node_power_profiles"

    id = Column(Integer, primary_key=True, index=True)
    node_id = Column(Integer, ForeignKey("nodes.id"), nullable=False, unique=True)
    cpu_cores = Column(Integer, nullable=False, default=4)
    cpu_tdp = Column(Float, nullable=False, default=95.0)
    ram_gb = Column(Integer, nullable=False, default=16)
    ram_tdp = Column(Float, nullable=False, default=10.0)
    disk_gb = Column(Integer, nullable=False, default=500)
    disk_tdp = Column(Float, nullable=False, default=5.0)
    base_power_watts = Column(Float, nullable=False, default=15.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class GridIntensityCache(Base):
    __tablename__ = "grid_intensity_cache"

    id = Column(Integer, primary_key=True, index=True)
    region = Column(String, nullable=False, unique=True, index=True)
    intensity = Column(Integer, nullable=False)
    cached_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=False)


class CarbonRecommendation(Base):
    __tablename__ = "carbon_recommendations"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=False)
    recommendation_type = Column(String, nullable=False)  # consolidation, time_shift, optimization
    potential_savings_kg = Column(Float, nullable=False)
    status = Column(String, nullable=False, default="pending")  # pending, accepted, rejected
    created_at = Column(DateTime, default=datetime.utcnow)
    accepted_at = Column(DateTime, nullable=True)
    rejected_at = Column(DateTime, nullable=True)


class RuleExecutionHistory(Base):
    __tablename__ = "rule_execution_history"

    id = Column(Integer, primary_key=True, index=True)
    rule_id = Column(Integer, ForeignKey("self_heal_rules.id"), nullable=False, index=True)
    node_id = Column(Integer, ForeignKey("nodes.id"), nullable=False, index=True)
    timestamp = Column(DateTime, nullable=False, index=True, default=datetime.utcnow)
    metric_value = Column(Float, nullable=False)
    action_taken = Column(String, nullable=False)
    success = Column(Boolean, nullable=False)
    error_message = Column(Text, nullable=True)
    before_value = Column(Float, nullable=True)
    after_value = Column(Float, nullable=True)
    improvement_percent = Column(Float, nullable=True)


class RuleTemplate(Base):
    __tablename__ = "rule_templates"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, unique=True)
    description = Column(Text, nullable=False)
    metric = Column(String, nullable=False)
    comparator = Column(String, nullable=False)
    threshold = Column(Float, nullable=False)
    action = Column(String, nullable=False)
    target = Column(String, nullable=False)
    category = Column(String, nullable=False)
    duration_min = Column(Integer, nullable=False, default=5)
    created_at = Column(DateTime, default=datetime.utcnow)


class AppSettings(Base):
    __tablename__ = "app_settings"

    id = Column(Integer, primary_key=True)
    key = Column(String, unique=True, nullable=False)
    value = Column(Text, nullable=False)
