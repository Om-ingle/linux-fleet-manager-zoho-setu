"""API request/response schemas (camelCase for frontend compatibility)."""
from datetime import datetime
from typing import Any, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


def to_camel(string: str) -> str:
    parts = string.split("_")
    return parts[0] + "".join(word.capitalize() for word in parts[1:])


class CamelModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
    )


# --- Nodes ---


class NodeCreate(CamelModel):
    hostname: str
    ip: str
    ssh_user: str = Field(default="ops", alias="sshUser")
    ssh_port: int = Field(default=22, alias="sshPort")
    role: str = "worker"
    region: str = "IN-WE"


class FleetNodeOut(CamelModel):
    id: str
    hostname: str
    ip: str
    ssh_user: Optional[str] = Field(default="ops", alias="sshUser")
    ssh_port: Optional[int] = Field(default=22, alias="sshPort")
    status: Literal["up", "warning", "down"]
    cpu: float = 0
    memory: float = 0
    disk: float = 0
    last_seen: str = Field(alias="lastSeen")
    role: str = "worker"
    region: str = "IN-WE"


# --- Predictions ---


class PredictionHistoryPoint(CamelModel):
    t: str
    score: float


class PredictionOut(CamelModel):
    id: str
    node_id: str = Field(alias="nodeId")
    hostname: str
    title: str
    detail: str = ""
    severity: Literal["critical", "warning", "info"]
    confidence: float
    eta_hours: int = Field(alias="etaHours")
    metric: str
    history: List[PredictionHistoryPoint] = []


# --- Carbon ---


class CarbonPoint(CamelModel):
    t: str
    kg: float


class NodeCarbon(CamelModel):
    node_id: str = Field(alias="nodeId")
    hostname: str
    kg: float


class CarbonSummaryOut(CamelModel):
    today_kg: float = Field(alias="todayKg")
    yesterday_kg: float = Field(alias="yesterdayKg")
    grid_intensity: int = Field(alias="gridIntensity")
    region: str
    series: List[CarbonPoint]
    per_node: List[NodeCarbon] = Field(alias="perNode")


class CarbonHistoryOut(CamelModel):
    series: List[CarbonPoint]
    per_node: List[NodeCarbon] = Field(alias="perNode")


# --- Audit ---


class AuditEventOut(CamelModel):
    id: str
    at: str
    actor: Literal["system", "user"]
    actor_name: str = Field(alias="actorName")
    message: str
    node_id: Optional[str] = Field(default=None, alias="nodeId")
    status: Literal["ok", "failed"]


# --- Automation ---


class SelfHealRuleCreate(CamelModel):
    metric: str
    comparator: Literal[">", "<", "=="]
    threshold: float
    duration_min: int = Field(alias="durationMin")
    action: Literal["restart_service", "cleanup", "throttle", "notify"]
    target: str
    enabled: bool = True


class SelfHealRuleOut(SelfHealRuleCreate):
    id: str


class SelfHealRulePatch(CamelModel):
    enabled: Optional[bool] = None
    metric: Optional[str] = None
    comparator: Optional[Literal[">", "<", "=="]] = None
    threshold: Optional[float] = None
    duration_min: Optional[int] = Field(default=None, alias="durationMin")
    action: Optional[Literal["restart_service", "cleanup", "throttle", "notify"]] = None
    target: Optional[str] = None


# --- Demand ---


class DemandSuggestionOut(CamelModel):
    id: str
    title: str
    detail: str = ""
    savings_kg: float = Field(alias="savingsKg")
    status: Literal["pending", "accepted", "scheduled", "dismissed"]
    scheduled_time: Optional[str] = Field(default=None, alias="scheduledTime")
    created_at: Optional[str] = Field(default=None, alias="createdAt")


class DemandScheduleRequest(CamelModel):
    scheduled_time: str = Field(alias="scheduledTime")


# --- Background Jobs ---


class BackgroundJobRunOut(CamelModel):
    id: int
    job_name: str = Field(alias="jobName")
    status: str
    triggered_by: str = Field(alias="triggeredBy")
    started_at: Optional[str] = Field(default=None, alias="startedAt")
    finished_at: Optional[str] = Field(default=None, alias="finishedAt")
    duration_seconds: Optional[float] = Field(default=None, alias="durationSeconds")
    result: Optional[Any] = None
    error: Optional[str] = None
    created_at: str = Field(alias="createdAt")


class BackgroundJobHistoryOut(CamelModel):
    runs: List[BackgroundJobRunOut]


# --- Playbooks ---


class PlaybookOut(CamelModel):
    id: str
    name: str
    description: str
    filename: str


class PlaybookRunRequest(CamelModel):
    node_ids: List[str] = Field(alias="nodeIds")


# --- Metrics ---


class FleetMetricsOut(CamelModel):
    total: int
    up: int
    down: int
    critical_predictions: int = Field(alias="criticalPredictions")
    auto_heals_today: int = Field(alias="autoHealsToday")


# --- Settings ---


class SettingsOut(CamelModel):
    api_base: str = Field(alias="apiBase")
    prometheus_url: str = Field(alias="prometheusUrl")
    grafana_url: str = Field(alias="grafanaUrl")
    refresh_interval: int = Field(alias="refreshInterval")
    theme: str = "auto"


class SettingsPatch(CamelModel):
    refresh_interval: Optional[int] = Field(default=None, alias="refreshInterval")
    theme: Optional[str] = None


class MessageResponse(CamelModel):
    status: str = "ok"
    message: str
