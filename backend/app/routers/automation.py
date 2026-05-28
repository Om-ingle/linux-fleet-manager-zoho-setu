from typing import List, Literal, Optional, Dict, Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Node
from app.schemas import (
    BackgroundJobHistoryOut,
    BackgroundJobRunOut,
    MessageResponse,
    SelfHealRuleCreate,
    SelfHealRuleOut,
    SelfHealRulePatch,
)
from app.services import self_healing as heal_service
from app.services.background_jobs import get_background_job_status, list_background_job_runs, run_background_job
from app.utils import isoformat

router = APIRouter()


class BackgroundJobRequest(BaseModel):
    job: Literal["predictions", "carbon", "rules", "all"] = "all"


class BackgroundJobHistoryQuery(BaseModel):
    limit: int = 50
    job: Optional[Literal["predictions", "carbon", "rules"]] = None


class RuleTemplateOverride(BaseModel):
    metric: Optional[str] = None
    comparator: Optional[str] = None
    threshold: Optional[float] = None
    action: Optional[str] = None
    target: Optional[str] = None
    duration_min: Optional[int] = None


class DryRunResult(BaseModel):
    rule_id: int
    node_id: int
    would_trigger: bool
    reason: str
    metric_value: float
    threshold: float
    action: Optional[str] = None
    target: Optional[str] = None


class RuleExecutionHistoryEntry(BaseModel):
    id: int
    rule_id: int
    node_id: int
    timestamp: str
    metric_value: float
    action_taken: str
    success: bool
    error_message: Optional[str] = None
    before_value: Optional[float] = None
    after_value: Optional[float] = None
    improvement_percent: Optional[float] = None


class RemediationSuccessStats(BaseModel):
    rule_id: int
    total_executions: int
    successful: int
    failed: int
    success_rate: float
    avg_improvement: float


def _parse_rule_id(rule_id: str) -> int:
    if rule_id.startswith("rule-"):
        return int(rule_id.replace("rule-", ""))
    return int(rule_id)


@router.get("/rules/", response_model=List[SelfHealRuleOut])
def list_rules(db: Session = Depends(get_db)):
    return heal_service.get_rules(db)


@router.post("/rules/", response_model=SelfHealRuleOut, status_code=201)
def create_rule(rule: SelfHealRuleCreate, db: Session = Depends(get_db)):
    try:
        return heal_service.create_rule(db, rule)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.patch("/rules/{rule_id}", response_model=SelfHealRuleOut)
def patch_rule(rule_id: str, patch: SelfHealRulePatch, db: Session = Depends(get_db)):
    try:
        out = heal_service.update_rule(db, _parse_rule_id(rule_id), patch)
        if not out:
            raise HTTPException(status_code=404, detail="Rule not found")
        return out
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/rules/{rule_id}", response_model=MessageResponse)
def delete_rule(rule_id: str, db: Session = Depends(get_db)):
    if not heal_service.delete_rule(db, _parse_rule_id(rule_id)):
        raise HTTPException(status_code=404, detail="Rule not found")
    return MessageResponse(message="Rule deleted")


@router.get("/rules/{rule_id}/history", response_model=List[RuleExecutionHistoryEntry])
def get_rule_history(rule_id: str, days: int = 7, db: Session = Depends(get_db)):
    """Get execution history for a specific rule."""
    history = heal_service.get_rule_execution_history(db, rule_id=_parse_rule_id(rule_id), days=days)
    return [
        RuleExecutionHistoryEntry(
            id=h.id,
            rule_id=h.rule_id,
            node_id=h.node_id,
            timestamp=isoformat(h.timestamp),
            metric_value=h.metric_value,
            action_taken=h.action_taken,
            success=h.success,
            error_message=h.error_message,
            before_value=h.before_value,
            after_value=h.after_value,
            improvement_percent=h.improvement_percent,
        )
        for h in history
    ]


@router.get("/rules/{rule_id}/success-stats", response_model=RemediationSuccessStats)
def get_rule_success_stats(rule_id: str, db: Session = Depends(get_db)):
    """Get remediation success statistics for a rule."""
    stats = heal_service.track_remediation_success(db, _parse_rule_id(rule_id))
    return RemediationSuccessStats(**stats)


@router.post("/rules/{rule_id}/dry-run", response_model=List[DryRunResult])
def dry_run_rule(rule_id: str, db: Session = Depends(get_db)):
    """Test a rule against all nodes without executing."""
    from app.models import SelfHealRule
    
    rule = db.query(SelfHealRule).filter(SelfHealRule.id == _parse_rule_id(rule_id)).first()
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    
    nodes = db.query(Node).all()
    results = []
    for node in nodes:
        result = heal_service.dry_run_rule(db, rule, node)
        results.append(DryRunResult(**result))
    
    return results


@router.get("/templates", response_model=List[Dict[str, Any]])
def list_templates(db: Session = Depends(get_db)):
    """Get all available rule templates."""
    return heal_service.get_rule_templates(db)


@router.post("/templates/{template_id}/create", response_model=SelfHealRuleOut, status_code=201)
def create_from_template(
    template_id: int,
    overrides: Optional[RuleTemplateOverride] = None,
    db: Session = Depends(get_db),
):
    """Create a rule from a template with optional overrides."""
    override_dict = overrides.model_dump(exclude_none=True) if overrides else None
    result = heal_service.create_rule_from_template(db, template_id, override_dict)
    if not result:
        raise HTTPException(status_code=404, detail="Template not found or invalid overrides")
    return result


@router.get("/jobs/status")
def job_status():
    return get_background_job_status()


@router.post("/jobs/run")
def job_run(payload: BackgroundJobRequest):
    return run_background_job(payload.job)


@router.get("/jobs/history", response_model=BackgroundJobHistoryOut)
def job_history(limit: int = 50, job: Optional[Literal["predictions", "carbon", "rules"]] = None):
    runs = list_background_job_runs(limit=limit, job_name=job)
    return BackgroundJobHistoryOut(
        runs=[
            BackgroundJobRunOut(
                id=r.id,
                jobName=r.job_name,
                status=r.status,
                triggeredBy=r.triggered_by,
                startedAt=isoformat(r.started_at) if r.started_at else None,
                finishedAt=isoformat(r.finished_at) if r.finished_at else None,
                durationSeconds=r.duration_seconds,
                result=r.result,
                error=r.error,
                createdAt=isoformat(r.created_at),
            )
            for r in runs
        ]
    )
