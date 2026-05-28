"""Self-healing rule management and evaluation."""
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Tuple

from sqlalchemy.orm import Session

from app.models import SelfHealRule, RuleExecutionHistory, RuleTemplate
from app.schemas import SelfHealRuleCreate, SelfHealRuleOut, SelfHealRulePatch
from app.services import audit as audit_service
from app.services.playbook_runner import submit_playbook
from app.services.metrics import get_cpu_usage, get_disk_usage, get_memory_usage
from app.utils import rule_id_str


def _metric_value(node, metric: str) -> float:
    if metric in ("cpu", "cpu_usage"):
        return get_cpu_usage(node)
    if metric in ("memory", "memory_usage", "memory_leak"):
        return get_memory_usage(node)
    if metric in ("disk", "disk_usage"):
        return get_disk_usage(node)
    return 0.0


def _compare(value: float, comparator: str, threshold: float) -> bool:
    if comparator == ">":
        return value > threshold
    if comparator == "<":
        return value < threshold
    return abs(value - threshold) < 0.01


def _resolve_playbook(rule: SelfHealRule) -> Optional[str]:
    metric = (rule.metric or "").lower()
    action = (rule.action or "").lower()
    target = (rule.target or "").lower()

    if action == "restart_service":
        if "nginx" in target or metric in ("cpu", "cpu_usage"):
            return "restart_nginx.yml"
        return "restart_nginx.yml"
    if action == "cleanup":
        return "clear_logs.yml"
    if action == "notify":
        return None
    if action == "throttle":
        return None
    return None


def to_rule_out(rule: SelfHealRule) -> SelfHealRuleOut:
    return SelfHealRuleOut(
        id=rule_id_str(rule.id),
        enabled=rule.enabled,
        metric=rule.metric,
        comparator=rule.comparator,  # type: ignore[arg-type]
        threshold=rule.threshold,
        durationMin=rule.duration_min,
        action=rule.action,  # type: ignore[arg-type]
        target=rule.target,
    )


# ============================================================================
# VALIDATION FUNCTIONS
# ============================================================================

def validate_rule(metric: str, comparator: str, threshold: float, action: str, target: str) -> Tuple[bool, Optional[str]]:
    """Validate rule parameters before saving.
    
    Returns: (is_valid, error_message)
    """
    valid_metrics = {"cpu", "cpu_usage", "memory", "memory_usage", "memory_leak", "disk", "disk_usage"}
    valid_comparators = {">", "<", "=="}
    valid_actions = {"restart_service", "restart_node", "scale_up", "scale_down", "alert", "custom", "throttle", "migrate", "cleanup", "notify"}
    
    if not metric or metric.lower() not in valid_metrics:
        return False, f"Invalid metric: {metric}. Must be one of: {', '.join(valid_metrics)}"
    
    if not comparator or comparator not in valid_comparators:
        return False, f"Invalid comparator: {comparator}. Must be one of: {', '.join(valid_comparators)}"
    
    if not isinstance(threshold, (int, float)) or threshold < 0 or threshold > 100:
        return False, f"Invalid threshold: {threshold}. Must be a number between 0 and 100"
    
    if not action or action.lower() not in valid_actions:
        return False, f"Invalid action: {action}. Must be one of: {', '.join(valid_actions)}"
    
    if not target or len(target.strip()) == 0:
        return False, "Target cannot be empty"
    
    return True, None


# ============================================================================
# CONFLICT DETECTION FUNCTIONS
# ============================================================================

def detect_rule_conflicts(db: Session, rule_id: Optional[int] = None) -> List[Dict]:
    """Detect conflicting rules.
    
    Returns list of conflicts with suggested resolutions.
    """
    conflicts = []
    rules = db.query(SelfHealRule).filter(SelfHealRule.enabled.is_(True)).all()
    
    # Check for conflicting actions on same metric
    metric_actions = {}
    for rule in rules:
        if rule.id == rule_id:  # Skip the rule being checked
            continue
        
        key = (rule.metric, rule.comparator, rule.threshold)
        if key not in metric_actions:
            metric_actions[key] = []
        metric_actions[key].append(rule)
    
    # Detect scale_up + scale_down conflicts
    for (metric, comp, threshold), rules_list in metric_actions.items():
        actions = [r.action for r in rules_list]
        if "scale_up" in actions and "scale_down" in actions:
            conflicts.append({
                "type": "conflicting_actions",
                "metric": metric,
                "threshold": threshold,
                "actions": actions,
                "suggestion": "Cannot have both scale_up and scale_down on same metric. Choose one or use different thresholds.",
            })
    
    return conflicts


# ============================================================================
# EXECUTION HISTORY TRACKING FUNCTIONS
# ============================================================================

def track_rule_execution(
    db: Session,
    rule_id: int,
    node_id: int,
    metric_value: float,
    action_taken: str,
    success: bool,
    error_message: Optional[str] = None,
    before_value: Optional[float] = None,
    after_value: Optional[float] = None,
) -> RuleExecutionHistory:
    """Track a rule execution event."""
    improvement_percent = None
    if before_value is not None and after_value is not None and before_value != 0:
        improvement_percent = ((before_value - after_value) / before_value) * 100
    
    history = RuleExecutionHistory(
        rule_id=rule_id,
        node_id=node_id,
        timestamp=datetime.utcnow(),
        metric_value=metric_value,
        action_taken=action_taken,
        success=success,
        error_message=error_message,
        before_value=before_value,
        after_value=after_value,
        improvement_percent=improvement_percent,
    )
    db.add(history)
    db.commit()
    db.refresh(history)
    return history


def get_rule_execution_history(
    db: Session,
    rule_id: Optional[int] = None,
    node_id: Optional[int] = None,
    days: int = 7,
) -> List[RuleExecutionHistory]:
    """Query rule execution history."""
    query = db.query(RuleExecutionHistory)
    
    if rule_id:
        query = query.filter(RuleExecutionHistory.rule_id == rule_id)
    
    if node_id:
        query = query.filter(RuleExecutionHistory.node_id == node_id)
    
    cutoff = datetime.utcnow() - timedelta(days=days)
    query = query.filter(RuleExecutionHistory.timestamp >= cutoff)
    
    return query.order_by(RuleExecutionHistory.timestamp.desc()).all()


# ============================================================================
# REMEDIATION SUCCESS TRACKING FUNCTIONS
# ============================================================================

def track_remediation_success(db: Session, rule_id: int) -> Dict:
    """Calculate remediation success rate for a rule."""
    history = db.query(RuleExecutionHistory).filter(
        RuleExecutionHistory.rule_id == rule_id
    ).all()
    
    if not history:
        return {
            "rule_id": rule_id,
            "total_executions": 0,
            "successful": 0,
            "failed": 0,
            "success_rate": 0.0,
            "avg_improvement": 0.0,
        }
    
    successful = sum(1 for h in history if h.success)
    failed = len(history) - successful
    
    improvements = [h.improvement_percent for h in history if h.improvement_percent is not None]
    avg_improvement = sum(improvements) / len(improvements) if improvements else 0.0
    
    success_rate = (successful / len(history)) * 100 if history else 0.0
    
    return {
        "rule_id": rule_id,
        "total_executions": len(history),
        "successful": successful,
        "failed": failed,
        "success_rate": success_rate,
        "avg_improvement": avg_improvement,
    }


# ============================================================================
# INTELLIGENT BACKOFF FUNCTIONS
# ============================================================================

def should_execute_rule(db: Session, rule: SelfHealRule, max_retries: int = 3) -> Tuple[bool, Optional[str]]:
    """Check if rule should execute based on backoff logic.
    
    Returns: (should_execute, reason)
    """
    if not rule.enabled:
        return False, "Rule is disabled"
    
    # Check cooldown period
    if rule.last_triggered is not None and rule.duration_min:
        elapsed = datetime.utcnow() - rule.last_triggered
        if elapsed.total_seconds() < rule.duration_min * 60:
            return False, f"In cooldown period (triggered {elapsed.total_seconds():.0f}s ago)"
    
    # Check failure count and implement backoff
    recent_history = db.query(RuleExecutionHistory).filter(
        RuleExecutionHistory.rule_id == rule.id,
        RuleExecutionHistory.timestamp >= datetime.utcnow() - timedelta(hours=1),
    ).all()
    
    if recent_history:
        failures = sum(1 for h in recent_history if not h.success)
        if failures >= max_retries:
            return False, f"Max retries ({max_retries}) exceeded in last hour"
    
    return True, None


# ============================================================================
# DRY-RUN FUNCTIONS
# ============================================================================

def dry_run_rule(db: Session, rule: SelfHealRule, node) -> Dict:
    """Test a rule without executing the action."""
    from app.services.metrics import is_node_up
    
    if not is_node_up(node):
        return {
            "rule_id": rule.id,
            "node_id": node.id,
            "would_trigger": False,
            "reason": "Node is offline",
            "metric_value": 0.0,
            "threshold": rule.threshold,
        }
    
    metric_value = _metric_value(node, rule.metric)
    would_trigger = _compare(metric_value, rule.comparator, rule.threshold)
    
    return {
        "rule_id": rule.id,
        "node_id": node.id,
        "would_trigger": would_trigger,
        "reason": f"Metric {rule.metric}={metric_value:.1f} {rule.comparator} {rule.threshold}" if would_trigger else f"Condition not met",
        "metric_value": metric_value,
        "threshold": rule.threshold,
        "action": rule.action if would_trigger else None,
        "target": rule.target if would_trigger else None,
    }


# ============================================================================
# TEMPLATE FUNCTIONS
# ============================================================================

def get_rule_templates(db: Session) -> List[Dict]:
    """Get all available rule templates."""
    templates = db.query(RuleTemplate).order_by(RuleTemplate.category, RuleTemplate.name).all()
    return [
        {
            "id": t.id,
            "name": t.name,
            "description": t.description,
            "metric": t.metric,
            "comparator": t.comparator,
            "threshold": t.threshold,
            "action": t.action,
            "target": t.target,
            "category": t.category,
            "duration_min": t.duration_min,
        }
        for t in templates
    ]


def create_rule_from_template(
    db: Session,
    template_id: int,
    overrides: Optional[Dict] = None,
) -> Optional[SelfHealRuleOut]:
    """Create a rule from a template with optional overrides."""
    template = db.query(RuleTemplate).filter(RuleTemplate.id == template_id).first()
    if not template:
        return None
    
    # Apply overrides
    metric = overrides.get("metric", template.metric) if overrides else template.metric
    comparator = overrides.get("comparator", template.comparator) if overrides else template.comparator
    threshold = overrides.get("threshold", template.threshold) if overrides else template.threshold
    action = overrides.get("action", template.action) if overrides else template.action
    target = overrides.get("target", template.target) if overrides else template.target
    duration_min = overrides.get("duration_min", template.duration_min) if overrides else template.duration_min
    
    # Validate
    is_valid, error = validate_rule(metric, comparator, threshold, action, target)
    if not is_valid:
        return None
    
    # Create rule
    rule_data = SelfHealRuleCreate(
        enabled=True,
        metric=metric,
        comparator=comparator,
        threshold=threshold,
        duration_min=duration_min,
        action=action,
        target=target,
    )
    return create_rule(db, rule_data)


# ============================================================================
# EXISTING FUNCTIONS (UPDATED)
# ============================================================================

def get_rules(db: Session) -> List[SelfHealRuleOut]:
    return [to_rule_out(r) for r in db.query(SelfHealRule).order_by(SelfHealRule.id).all()]


def create_rule(db: Session, data: SelfHealRuleCreate) -> SelfHealRuleOut:
    # Validate before creating
    is_valid, error = validate_rule(data.metric, data.comparator, data.threshold, data.action, data.target)
    if not is_valid:
        raise ValueError(error)
    
    # Check for conflicts
    conflicts = detect_rule_conflicts(db)
    if conflicts:
        # Log warning but allow creation
        audit_service.log_event(
            db, "system", "rule-validation",
            f"Warning: Potential conflicts detected when creating rule for {data.metric}. {len(conflicts)} conflict(s) found."
        )
    
    rule = SelfHealRule(
        enabled=data.enabled,
        metric=data.metric,
        comparator=data.comparator,
        threshold=data.threshold,
        duration_min=data.duration_min,
        action=data.action,
        target=data.target,
    )
    db.add(rule)
    db.commit()
    db.refresh(rule)
    audit_service.log_event(db, "user", "you", f"Created rule for {data.metric} {data.comparator} {data.threshold}.")
    return to_rule_out(rule)


def update_rule(db: Session, rule_id: int, patch: SelfHealRulePatch) -> Optional[SelfHealRuleOut]:
    rule = db.query(SelfHealRule).filter(SelfHealRule.id == rule_id).first()
    if not rule:
        return None
    
    # Validate if metric/comparator/threshold/action/target are being updated
    metric = patch.metric if patch.metric is not None else rule.metric
    comparator = patch.comparator if patch.comparator is not None else rule.comparator
    threshold = patch.threshold if patch.threshold is not None else rule.threshold
    action = patch.action if patch.action is not None else rule.action
    target = patch.target if patch.target is not None else rule.target
    
    is_valid, error = validate_rule(metric, comparator, threshold, action, target)
    if not is_valid:
        raise ValueError(error)
    
    for field, value in patch.model_dump(exclude_unset=True, by_alias=False).items():
        if field == "duration_min" and value is not None:
            setattr(rule, "duration_min", value)
        elif value is not None:
            setattr(rule, field, value)
    db.commit()
    db.refresh(rule)
    return to_rule_out(rule)


def delete_rule(db: Session, rule_id: int) -> bool:
    rule = db.query(SelfHealRule).filter(SelfHealRule.id == rule_id).first()
    if not rule:
        return False
    db.delete(rule)
    db.commit()
    audit_service.log_event(db, "user", "you", f"Deleted self-heal rule {rule_id}.")
    return True


def evaluate_rules(db: Session, nodes: list, queue_playbooks: bool = False) -> int:
    """Evaluate enabled rules; returns count of triggers."""
    from app.services.metrics import is_node_up

    triggered = 0
    rules = db.query(SelfHealRule).filter(SelfHealRule.enabled.is_(True)).all()
    now = datetime.utcnow()
    
    for rule in rules:
        for node in nodes:
            if node.status == "offline" or not is_node_up(node):
                continue
            
            # Check if rule should execute (backoff logic)
            should_exec, reason = should_execute_rule(db, rule)
            if not should_exec:
                continue
            
            # Check for conflicts
            conflicts = detect_rule_conflicts(db, rule.id)
            if conflicts:
                audit_service.log_event(
                    db,
                    "system",
                    "rule-conflict",
                    f"Skipping rule {rule.id} due to conflicts: {conflicts}",
                    node_id=node.id,
                )
                continue
            
            # Evaluate rule condition
            value = _metric_value(node, rule.metric)
            if _compare(value, rule.comparator, rule.threshold):
                rule.last_triggered = datetime.utcnow()
                
                # Track execution
                track_rule_execution(
                    db,
                    rule.id,
                    node.id,
                    value,
                    rule.action,
                    success=True,
                    before_value=value,
                )
                
                audit_service.log_event(
                    db,
                    "system",
                    "auto-heal",
                    f"{rule.action} on {rule.target} for {node.hostname} ({rule.metric}={value:.1f}).",
                    node_id=node.id,
                )
                
                if queue_playbooks:
                    playbook = _resolve_playbook(rule)
                    if playbook:
                        submit_playbook(node.id, playbook, [node.ip_address])
                
                triggered += 1
    
    if triggered:
        db.commit()
    return triggered
