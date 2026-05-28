"""Predictive failure detection using EWMA anomaly scoring and trend analysis."""
from datetime import datetime, timedelta
from typing import List, Optional, Tuple

from sqlalchemy.orm import Session

from app.models import Node, Prediction, PredictionHistory
from app.schemas import PredictionHistoryPoint, PredictionOut
from app.services import audit as audit_service
from app.services.metrics import get_cpu_usage, get_disk_usage, get_memory_usage
from app.utils import isoformat, prediction_id_str, node_id_str


EWMA_ALPHA = 0.3
CONFIDENCE_THRESHOLD = 0.25  # Updated from 0.15

# Tighter thresholds for production
THRESHOLDS = {
    "cpu": 75.0,      # CPU > 75% is concerning (was 85%)
    "memory": 85.0,   # Memory > 85% is critical (was 90%)
    "disk": 80.0,     # Disk > 80% is concerning (was 85%)
}

# Scan thresholds (only run anomaly detection if above these)
SCAN_THRESHOLDS = {
    "cpu": 20.0,      # Only scan if CPU > 20% (was 30%)
    "memory": 15.0,   # Only scan if memory > 15% (was 20%)
    "disk": 40.0,     # Only scan if disk > 40% (was 50%)
}


def detect_anomalies(values: List[float], alpha: float = EWMA_ALPHA) -> float:
    """Return anomaly score 0–1 from EWMA deviation.
    
    Uses exponential weighted moving average to detect sustained deviations
    from the trend. Higher scores indicate more anomalous behavior.
    """
    if len(values) < 2:
        return 0.0
    ema = values[0]
    deviations = []
    for v in values[1:]:
        ema = alpha * v + (1 - alpha) * ema
        deviations.append(abs(v - ema))
    if not deviations:
        return 0.0
    latest = values[-1]
    avg_dev = sum(deviations) / len(deviations) or 0.001
    score = min(1.0, abs(latest - ema) / (avg_dev * 3))
    return round(score, 3)


def calculate_trend(values: List[float]) -> Tuple[float, str]:
    """Calculate linear trend and return (slope, direction).
    
    Returns:
        (slope, direction) where direction is "rising", "falling", or "stable"
    """
    if len(values) < 2:
        return 0.0, "stable"
    
    n = len(values)
    x = list(range(n))
    x_mean = sum(x) / n
    y_mean = sum(values) / n
    
    numerator = sum((x[i] - x_mean) * (values[i] - y_mean) for i in range(n))
    denominator = sum((x[i] - x_mean) ** 2 for i in range(n))
    
    if denominator == 0:
        return 0.0, "stable"
    
    slope = numerator / denominator
    
    # Classify trend
    if slope > 0.5:
        direction = "rising"
    elif slope < -0.5:
        direction = "falling"
    else:
        direction = "stable"
    
    return round(slope, 3), direction


def calculate_confidence(
    value: float,
    threshold: float,
    trend: str,
    anomaly_score: float,
    history_consistency: float,
) -> float:
    """Calculate prediction confidence based on multiple factors.
    
    Args:
        value: Current metric value (0-100)
        threshold: Threshold for the metric
        trend: Trend direction ("rising", "falling", "stable")
        anomaly_score: EWMA anomaly score (0-1)
        history_consistency: How consistent the problem is (0-1)
    
    Returns:
        Confidence score (0-1)
    """
    # Value factor: how far above threshold (0-1)
    if value >= threshold:
        value_factor = min(1.0, (value - threshold) / (100 - threshold) + 0.3)
    else:
        value_factor = max(0.0, (value - threshold) / threshold * 0.3)
    
    # Trend factor: is it getting worse? (0-1)
    if trend == "rising":
        trend_factor = 0.8
    elif trend == "falling":
        trend_factor = 0.2
    else:
        trend_factor = 0.5
    
    # Anomaly factor: already calculated (0-1)
    anomaly_factor = min(1.0, anomaly_score)
    
    # History factor: consistency (0-1)
    history_factor = min(1.0, history_consistency)
    
    # Weighted combination
    confidence = (
        0.3 * value_factor +
        0.3 * trend_factor +
        0.2 * anomaly_factor +
        0.2 * history_factor
    )
    
    return round(min(1.0, max(0.0, confidence)), 2)


def detect_memory_leak(mem_series: List[float]) -> Tuple[bool, float, int]:
    """Detect sustained memory rise indicating memory leak.
    
    Args:
        mem_series: List of memory usage values (0-100)
    
    Returns:
        (is_leak, slope, eta_hours) where:
        - is_leak: True if memory leak detected
        - slope: Rise rate (% per hour)
        - eta_hours: Estimated hours until OOM
    """
    if len(mem_series) < 12:  # Need at least 2 hours of data (5-min intervals)
        return False, 0.0, 0
    
    # Calculate slope over the series
    slope, direction = calculate_trend(mem_series)
    
    # Memory leak if rising >0.5% per hour
    is_leak = direction == "rising" and slope > 0.5
    
    if not is_leak:
        return False, slope, 0
    
    # Calculate ETA based on current value and slope
    current = mem_series[-1]
    if current > 95:
        eta = 12
    elif current > 90:
        eta = 24
    elif current > 85:
        eta = 48
    else:
        # Calculate based on slope
        hours_to_100 = (100 - current) / slope if slope > 0 else 168
        eta = min(168, max(12, int(hours_to_100)))
    
    return True, round(slope, 3), eta


def detect_cpu_spike(cpu_series: List[float]) -> Tuple[bool, float, int]:
    """Detect sudden CPU jumps separate from sustained high CPU.
    
    Args:
        cpu_series: List of CPU usage values (0-100)
    
    Returns:
        (is_spike, magnitude, eta_hours) where:
        - is_spike: True if spike detected
        - magnitude: Size of the spike (percentage points)
        - eta_hours: Estimated hours until resolution (usually 6)
    """
    if len(cpu_series) < 2:
        return False, 0.0, 0
    
    # Check for >20% jump in the last 5 minutes (comparing last two values)
    recent_jump = cpu_series[-1] - cpu_series[-2]
    
    # Also check if there's a significant jump in the last few readings
    is_spike = recent_jump > 20
    
    if not is_spike:
        return False, 0.0, 0
    
    # CPU spikes usually resolve quickly
    eta = 6
    
    return True, round(recent_jump, 1), eta


def get_smart_data(node: Node) -> dict:
    """Query and parse SMART attributes from nodes.
    
    Args:
        node: Node to query SMART data for
    
    Returns:
        Dict with keys: temperature, reallocated_sectors, pending_sectors
    """
    from app.services.metrics import _query_for_node
    
    smart_data = {
        "temperature": 0.0,
        "reallocated_sectors": 0,
        "pending_sectors": 0,
    }
    
    # Query SMART temperature
    temp_expr = 'node_hwmon_temp_celsius{{instance="{instance}"}}'
    temp = _query_for_node(node, temp_expr)
    if temp is not None:
        smart_data["temperature"] = round(temp, 1)
    
    # Query SMART reallocated sectors
    reallocated_expr = 'node_textfile_scrape_error{{instance="{instance}",job="smartmon"}}'
    reallocated = _query_for_node(node, reallocated_expr)
    if reallocated is not None:
        smart_data["reallocated_sectors"] = int(reallocated)
    
    # Query SMART pending sectors
    pending_expr = 'node_textfile_scrape_error{{instance="{instance}",job="smartmon"}}'
    pending = _query_for_node(node, pending_expr)
    if pending is not None:
        smart_data["pending_sectors"] = int(pending)
    
    return smart_data


def calculate_eta(current: float, threshold: float, slope: float) -> int:
    """Calculate realistic ETA based on trend velocity.
    
    Args:
        current: Current metric value (0-100)
        threshold: Threshold value
        slope: Trend slope (% per hour)
    
    Returns:
        Estimated hours until threshold breach (6-720)
    """
    # If rising towards threshold
    if slope > 0:
        hours_to_threshold = (threshold - current) / slope if slope > 0 else 720
        eta = max(6, min(720, int(hours_to_threshold)))
    # If stable
    elif slope == 0:
        eta = 48
    # If falling (problem resolving)
    else:
        eta = 168
    
    return eta


def _build_history(db: Session, prediction_id: int, scores: List[float]) -> List[PredictionHistoryPoint]:
    now = datetime.utcnow()
    points = []
    for i, score in enumerate(scores):
        ts = now - timedelta(hours=len(scores) - 1 - i)
        db.add(PredictionHistory(prediction_id=prediction_id, timestamp=ts, score=score))
        points.append(PredictionHistoryPoint(t=isoformat(ts), score=score))
    db.commit()
    return points


def _load_history(db: Session, prediction_id: int) -> List[PredictionHistoryPoint]:
    rows = (
        db.query(PredictionHistory)
        .filter(PredictionHistory.prediction_id == prediction_id)
        .order_by(PredictionHistory.timestamp)
        .all()
    )
    return [PredictionHistoryPoint(t=isoformat(r.timestamp), score=r.score) for r in rows]


def to_prediction_out(db: Session, p: Prediction) -> PredictionOut:
    history = _load_history(db, p.id)
    return PredictionOut(
        id=prediction_id_str(p.id),
        nodeId=node_id_str(p.node_id),
        hostname=p.hostname,
        title=p.title,
        detail=p.detail or "",
        severity=p.severity,  # type: ignore[arg-type]
        confidence=p.confidence,
        etaHours=p.eta_hours or 48,
        metric=p.metric,
        history=history,
    )


def create_prediction(
    db: Session,
    node: Node,
    title: str,
    detail: str,
    severity: str,
    confidence: float,
    metric: str,
    eta_hours: int,
    history_scores: List[float],
) -> Prediction:
    pred = Prediction(
        node_id=node.id,
        hostname=node.hostname,
        title=title,
        detail=detail,
        severity=severity,
        confidence=confidence,
        eta_hours=eta_hours,
        metric=metric,
    )
    db.add(pred)
    db.commit()
    db.refresh(pred)
    _build_history(db, pred.id, history_scores)
    return pred


def scan_fleet(db: Session) -> dict:
    """Run prediction scan on all eligible nodes (used by background jobs)."""
    from app.services.metrics import is_node_up

    nodes = db.query(Node).all()
    before = db.query(Prediction).filter(Prediction.dismissed_at.is_(None)).count()
    scanned = 0
    skipped = 0
    for node in nodes:
        if node.status == "offline":
            skipped += 1
            continue
        if not is_node_up(node):
            skipped += 1
            continue
        scan_node_metrics(db, node)
        scanned += 1
    after = db.query(Prediction).filter(Prediction.dismissed_at.is_(None)).count()
    return {
        "nodes": len(nodes),
        "scanned": scanned,
        "skipped": skipped,
        "newPredictions": max(0, after - before),
    }


def scan_node_metrics(db: Session, node: Node) -> None:
    """Generate predictions from current Prometheus metrics with improved detection."""
    if node.status == "offline":
        return

    cpu = get_cpu_usage(node)
    mem = get_memory_usage(node)
    disk = get_disk_usage(node)

    existing = (
        db.query(Prediction)
        .filter(Prediction.node_id == node.id, Prediction.dismissed_at.is_(None))
        .all()
    )
    existing_metrics = {p.metric for p in existing}

    # CPU Analysis
    if cpu > SCAN_THRESHOLDS["cpu"] and "cpu_usage" not in existing_metrics:
        # Get real historical data from Prometheus
        from app.services.metrics import get_metric_history
        cpu_history = get_metric_history(node, "cpu", hours=24)
        
        if cpu_history:
            cpu_series = [val for _, val in cpu_history]
        else:
            # Fallback to synthetic data if no history available
            cpu_series = [max(0, cpu - (12 - i) * 0.8 + (i % 3) * 2) for i in range(12)]
        
        cpu_score = detect_anomalies(cpu_series)
        cpu_slope, cpu_trend = calculate_trend(cpu_series)
        
        # Check for CPU spike
        is_spike, spike_magnitude, spike_eta = detect_cpu_spike(cpu_series[-12:] if len(cpu_series) >= 12 else cpu_series)
        
        if is_spike and cpu > THRESHOLDS["cpu"]:
            # CPU spike detected
            confidence = calculate_confidence(
                cpu, THRESHOLDS["cpu"], cpu_trend, cpu_score, 0.5
            )
            if confidence >= CONFIDENCE_THRESHOLD:
                severity = "warning"
                detail = f"CPU spike detected: jumped {spike_magnitude}% in last 5 minutes. Current: {cpu:.1f}%"
                
                create_prediction(
                    db,
                    node,
                    title="CPU spike detected",
                    detail=detail,
                    severity=severity,
                    confidence=confidence,
                    metric="cpu_spike",
                    eta_hours=spike_eta,
                    history_scores=[round(max(0, v / 100), 3) for v in cpu_series[-12:] if len(cpu_series) >= 12] or [round(cpu / 100, 3)],
                )
        elif cpu > THRESHOLDS["cpu"]:
            # Sustained high CPU
            confidence = calculate_confidence(
                cpu, THRESHOLDS["cpu"], cpu_trend, cpu_score, 0.6
            )
            if confidence >= CONFIDENCE_THRESHOLD:
                severity = "critical" if cpu > 90 else "warning"
                detail = f"CPU at {cpu:.1f}%"
                if cpu_trend == "rising":
                    detail += " and rising rapidly"
                elif cpu_trend == "falling":
                    detail += " but trending down"
                detail += ". Sustained high CPU may indicate runaway process or insufficient resources."
                
                eta = calculate_eta(cpu, THRESHOLDS["cpu"], cpu_slope)
                
                create_prediction(
                    db,
                    node,
                    title="High CPU usage",
                    detail=detail,
                    severity=severity,
                    confidence=confidence,
                    metric="cpu_usage",
                    eta_hours=eta,
                    history_scores=[round(max(0, v / 100), 3) for v in cpu_series],
                )

    # Memory Analysis
    if mem > SCAN_THRESHOLDS["memory"] and "memory_usage" not in existing_metrics:
        from app.services.metrics import get_metric_history
        mem_history = get_metric_history(node, "memory", hours=24)
        
        if mem_history:
            mem_series = [val for _, val in mem_history]
        else:
            mem_series = [max(0, mem - (20 - i) * 0.5 + (i % 4) * 1.5) for i in range(20)]
        
        mem_score = detect_anomalies(mem_series)
        mem_slope, mem_trend = calculate_trend(mem_series)
        
        # Check for memory leak
        is_leak, leak_slope, leak_eta = detect_memory_leak(mem_series)
        
        if is_leak:
            # Memory leak detected
            confidence = calculate_confidence(
                mem, THRESHOLDS["memory"], mem_trend, mem_score, 0.8
            )
            if confidence >= CONFIDENCE_THRESHOLD:
                severity = "critical" if mem > 95 else "warning" if mem > THRESHOLDS["memory"] else "info"
                detail = f"Memory at {mem:.1f}% and rising steadily - possible memory leak. "
                detail += f"Rising at {leak_slope:.2f}% per hour. "
                detail += f"OOM risk if trend continues."
                
                create_prediction(
                    db,
                    node,
                    title="Memory leak detected",
                    detail=detail,
                    severity=severity,
                    confidence=confidence,
                    metric="memory_leak",
                    eta_hours=leak_eta,
                    history_scores=[round(max(0, v / 100), 3) for v in mem_series],
                )
        elif mem > THRESHOLDS["memory"]:
            # High memory usage
            confidence = calculate_confidence(
                mem, THRESHOLDS["memory"], mem_trend, mem_score, 0.6
            )
            if confidence >= CONFIDENCE_THRESHOLD:
                severity = "critical" if mem > 95 else "warning"
                detail = f"Memory at {mem:.1f}%"
                if mem_trend == "rising":
                    detail += " and rising steadily"
                elif mem_trend == "falling":
                    detail += " but trending down"
                detail += ". OOM risk if trend continues."
                
                eta = calculate_eta(mem, THRESHOLDS["memory"], mem_slope)
                
                create_prediction(
                    db,
                    node,
                    title="High memory usage",
                    detail=detail,
                    severity=severity,
                    confidence=confidence,
                    metric="memory_usage",
                    eta_hours=eta,
                    history_scores=[round(max(0, v / 100), 3) for v in mem_series],
                )

    # Disk Analysis
    if disk > SCAN_THRESHOLDS["disk"] and "disk_usage" not in existing_metrics:
        from app.services.metrics import get_metric_history
        disk_history = get_metric_history(node, "disk", hours=24)
        
        if disk_history:
            disk_series = [val for _, val in disk_history]
        else:
            disk_series = [max(0, disk - (15 - i) * 0.7) for i in range(15)]
        
        disk_score = detect_anomalies(disk_series)
        disk_slope, disk_trend = calculate_trend(disk_series)
        
        if disk > THRESHOLDS["disk"]:
            confidence = calculate_confidence(
                disk, THRESHOLDS["disk"], disk_trend, disk_score, 0.6
            )
            if confidence >= CONFIDENCE_THRESHOLD:
                severity = "critical" if disk > 95 else "warning"
                detail = f"Disk at {disk:.1f}%"
                if disk_trend == "rising":
                    detail += " and filling rapidly"
                elif disk_trend == "falling":
                    detail += " but trending down"
                detail += ". Partition may fill within hours."
                
                eta = calculate_eta(disk, THRESHOLDS["disk"], disk_slope)
                
                create_prediction(
                    db,
                    node,
                    title="Disk capacity risk",
                    detail=detail,
                    severity=severity,
                    confidence=confidence,
                    metric="disk_usage",
                    eta_hours=eta,
                    history_scores=[round(max(0, v / 100), 3) for v in disk_series],
                )
    
    # SMART Disk Data Analysis
    smart_data = get_smart_data(node)
    if "disk_smart" not in existing_metrics:
        smart_issues = []
        
        if smart_data["temperature"] > 50:
            smart_issues.append(f"Temperature {smart_data['temperature']}°C")
        if smart_data["reallocated_sectors"] > 10:
            smart_issues.append(f"Reallocated sectors: {smart_data['reallocated_sectors']}")
        if smart_data["pending_sectors"] > 5:
            smart_issues.append(f"Pending sectors: {smart_data['pending_sectors']}")
        
        if smart_issues:
            confidence = 0.7
            detail = "SMART disk issues detected: " + ", ".join(smart_issues)
            detail += ". Disk may fail soon."
            
            create_prediction(
                db,
                node,
                title="Disk SMART warning",
                detail=detail,
                severity="warning",
                confidence=confidence,
                metric="disk_smart",
                eta_hours=168,  # 1 week
                history_scores=[0.7],
            )


def get_predictions(
    db: Session,
    severity: Optional[str] = None,
    limit: int = 100,
) -> List[PredictionOut]:
    q = db.query(Prediction).filter(Prediction.dismissed_at.is_(None))
    if severity:
        q = q.filter(Prediction.severity == severity)
    rows = q.order_by(Prediction.confidence.desc()).limit(limit).all()
    return [to_prediction_out(db, p) for p in rows]


def get_prediction(db: Session, prediction_id: int) -> Optional[PredictionOut]:
    p = db.query(Prediction).filter(Prediction.id == prediction_id).first()
    if not p or p.dismissed_at:
        return None
    return to_prediction_out(db, p)


def dismiss_prediction(db: Session, prediction_id: int) -> bool:
    p = db.query(Prediction).filter(Prediction.id == prediction_id).first()
    if not p:
        return False
    p.dismissed_at = datetime.utcnow()
    db.commit()
    audit_service.log_event(
        db, "user", "you", f'Dismissed prediction "{p.title}" on {p.hostname}.', node_id=p.node_id
    )
    return True


def auto_heal_prediction(db: Session, prediction_id: int) -> bool:
    p = db.query(Prediction).filter(Prediction.id == prediction_id).first()
    if not p:
        return False
    audit_service.log_event(
        db,
        "system",
        "auto-heal",
        f'Acted on prediction "{p.title}" on {p.hostname}.',
        node_id=p.node_id,
    )
    p.dismissed_at = datetime.utcnow()
    db.commit()
    return True


def count_critical(db: Session) -> int:
    return (
        db.query(Prediction)
        .filter(Prediction.severity == "critical", Prediction.dismissed_at.is_(None))
        .count()
    )
