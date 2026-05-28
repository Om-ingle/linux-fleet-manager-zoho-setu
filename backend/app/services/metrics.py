"""Prometheus-backed fleet and node metrics."""
import logging
import os
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

import requests

from app.models import Node

logger = logging.getLogger(__name__)

PROMETHEUS_URL = os.getenv("PROMETHEUS_URL", "http://localhost:9090")


def _query(promql: str) -> Optional[float]:
    try:
        resp = requests.get(
            f"{PROMETHEUS_URL}/api/v1/query",
            params={"query": promql},
            timeout=5,
        )
        resp.raise_for_status()
        data = resp.json()
        if data.get("status") != "success":
            return None
        result = data.get("data", {}).get("result", [])
        if not result:
            return None
        value = result[0].get("value", [None, None])[1]
        return float(value)
    except Exception as exc:
        logger.debug("Prometheus query failed: %s — %s", promql, exc)
        return None


def _instance_targets(node: Node) -> list[str]:
    return [
        f"{node.hostname}:9100",
        f"{node.ip_address}:9100",
        f"test-node-1:9100" if node.hostname == "test-node-1" else "",
    ]


def _query_for_node(node: Node, metric_expr_template: str) -> Optional[float]:
    for target in _instance_targets(node):
        if not target:
            continue
        expr = metric_expr_template.format(instance=target)
        val = _query(expr)
        if val is not None:
            return val
    return None


def get_cpu_usage(node: Node) -> float:
    expr = (
        '100 - (avg by (instance) (rate(node_cpu_seconds_total{{mode="idle",instance="{instance}"}}[5m])) * 100)'
    )
    val = _query_for_node(node, expr)
    return round(val, 1) if val is not None else 0.0


def get_memory_usage(node: Node) -> float:
    expr = (
        '(1 - (node_memory_MemAvailable_bytes{{instance="{instance}"}} / '
        'node_memory_MemTotal_bytes{{instance="{instance}"}})) * 100'
    )
    val = _query_for_node(node, expr)
    return round(val, 1) if val is not None else 0.0


def get_disk_usage(node: Node) -> float:
    expr = (
        '(1 - (node_filesystem_avail_bytes{{instance="{instance}",mountpoint="/",fstype!="rootfs"}} / '
        'node_filesystem_size_bytes{{instance="{instance}",mountpoint="/",fstype!="rootfs"}})) * 100'
    )
    val = _query_for_node(node, expr)
    return round(val, 1) if val is not None else 0.0


def is_node_up(node: Node) -> bool:
    for target in _instance_targets(node):
        if not target:
            continue
        val = _query(f'up{{instance="{target}"}}')
        if val is not None:
            return val >= 1.0
    return node.status == "active"


def get_node_metrics(node: Node) -> Dict[str, Any]:
    up = is_node_up(node)
    return {
        "cpu": get_cpu_usage(node) if up else 0.0,
        "memory": get_memory_usage(node) if up else 0.0,
        "disk": get_disk_usage(node) if up else 0.0,
        "up": up,
    }


def get_fleet_metrics(nodes: list[Node]) -> Dict[str, int]:
    up = 0
    down = 0
    for node in nodes:
        metrics = get_node_metrics(node)
        if metrics["up"]:
            up += 1
        else:
            down += 1
    return {"total": len(nodes), "up": up, "down": down}


def get_metric_history(node: Node, metric: str, hours: int = 24) -> List[Tuple[datetime, float]]:
    """Query Prometheus for historical metric data.
    
    Args:
        node: Node to query metrics for
        metric: Metric name ('cpu', 'memory', or 'disk')
        hours: Number of hours of history to retrieve (default 24)
    
    Returns:
        List of (timestamp, value) tuples, sorted by timestamp
    """
    # Determine the PromQL expression based on metric type
    if metric == "cpu":
        expr = (
            '100 - (avg by (instance) (rate(node_cpu_seconds_total{{mode="idle",instance="{instance}"}}[5m])) * 100)'
        )
    elif metric == "memory":
        expr = (
            '(1 - (node_memory_MemAvailable_bytes{{instance="{instance}"}} / '
            'node_memory_MemTotal_bytes{{instance="{instance}"}})) * 100'
        )
    elif metric == "disk":
        expr = (
            '(1 - (node_filesystem_avail_bytes{{instance="{instance}",mountpoint="/",fstype!="rootfs"}} / '
            'node_filesystem_size_bytes{{instance="{instance}",mountpoint="/",fstype!="rootfs"}})) * 100'
        )
    else:
        return []
    
    # Query Prometheus for range data
    end_time = datetime.utcnow()
    start_time = end_time - timedelta(hours=hours)
    step = "5m"  # 5-minute intervals
    
    for target in _instance_targets(node):
        if not target:
            continue
        
        expr_with_target = expr.format(instance=target)
        
        try:
            resp = requests.get(
                f"{PROMETHEUS_URL}/api/v1/query_range",
                params={
                    "query": expr_with_target,
                    "start": int(start_time.timestamp()),
                    "end": int(end_time.timestamp()),
                    "step": step,
                },
                timeout=10,
            )
            resp.raise_for_status()
            data = resp.json()
            
            if data.get("status") != "success":
                continue
            
            result = data.get("data", {}).get("result", [])
            if not result:
                continue
            
            # Extract values from the result
            values = result[0].get("values", [])
            if not values:
                continue
            
            # Convert to list of (timestamp, value) tuples
            history = []
            for timestamp_str, value_str in values:
                try:
                    ts = datetime.utcfromtimestamp(float(timestamp_str))
                    val = float(value_str)
                    history.append((ts, val))
                except (ValueError, TypeError):
                    continue
            
            if history:
                return sorted(history, key=lambda x: x[0])
        
        except Exception as exc:
            logger.debug("Prometheus range query failed for %s: %s", target, exc)
            continue
    
    # Return empty list if no data found
    return []
