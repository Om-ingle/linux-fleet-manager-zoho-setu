"""Demand response and workload optimization service."""
from datetime import datetime, timedelta
from typing import List, Optional, Dict

from sqlalchemy.orm import Session

from app.models import DemandSuggestion, Node, CarbonData
from app.schemas import DemandSuggestionOut
from app.services import audit as audit_service
from app.utils import rule_id_str


def get_suggestions(db: Session, status: Optional[str] = None) -> List[DemandSuggestionOut]:
    """Get all demand response suggestions."""
    query = db.query(DemandSuggestion)
    
    if status:
        query = query.filter(DemandSuggestion.status == status)
    
    return [to_suggestion_out(s) for s in query.order_by(DemandSuggestion.created_at.desc()).all()]


def to_suggestion_out(suggestion: DemandSuggestion) -> DemandSuggestionOut:
    """Convert DemandSuggestion to output schema."""
    return DemandSuggestionOut(
        id=str(suggestion.id) if suggestion.id else "pending",
        title=suggestion.title,
        detail=suggestion.detail,
        savings_kg=suggestion.savings_kg,
        status=suggestion.status,
        scheduled_time=suggestion.scheduled_time.isoformat() if suggestion.scheduled_time else None,
        created_at=suggestion.created_at.isoformat() if suggestion.created_at else datetime.utcnow().isoformat(),
    )


# ============================================================================
# SUGGESTION GENERATION FUNCTIONS
# ============================================================================

def analyze_workload_consolidation(db: Session) -> Optional[Dict]:
    """Analyze if workloads can be consolidated to fewer nodes.
    
    Returns suggestion if consolidation would save carbon/cost.
    """
    nodes = db.query(Node).filter(Node.status == "active").all()
    
    if len(nodes) < 2:
        return None
    
    # Calculate average utilization
    from app.services.metrics import get_cpu_usage, get_memory_usage
    
    total_cpu = 0
    total_mem = 0
    for node in nodes:
        total_cpu += get_cpu_usage(node)
        total_mem += get_memory_usage(node)
    
    avg_cpu = total_cpu / len(nodes) if nodes else 0
    avg_mem = total_mem / len(nodes) if nodes else 0
    
    # If average utilization is low, suggest consolidation
    if avg_cpu < 30 and avg_mem < 40:
        # Estimate savings: consolidate to 70% of nodes
        nodes_to_consolidate = max(1, int(len(nodes) * 0.3))
        
        # Estimate power savings (assume 100W per node)
        power_saved_watts = nodes_to_consolidate * 100
        hours_per_day = 24
        kwh_per_day = (power_saved_watts * hours_per_day) / 1000
        
        # Estimate carbon savings (342 g CO2/kWh for India)
        carbon_saved_kg = (kwh_per_day * 342) / 1000
        
        return {
            "title": "Consolidate Workloads",
            "detail": f"Current average CPU: {avg_cpu:.1f}%, Memory: {avg_mem:.1f}%. Consider consolidating workloads to {len(nodes) - nodes_to_consolidate} nodes and powering down {nodes_to_consolidate} nodes.",
            "savings_kg": carbon_saved_kg,
            "type": "consolidation",
        }
    
    return None


def analyze_time_shifting(db: Session) -> Optional[Dict]:
    """Analyze if workloads can be shifted to low-carbon hours.
    
    Returns suggestion if time-shifting would save carbon.
    """
    # Get carbon data for last 24 hours
    cutoff = datetime.utcnow() - timedelta(hours=24)
    carbon_data = db.query(CarbonData).filter(
        CarbonData.timestamp >= cutoff
    ).all()
    
    if not carbon_data:
        return None
    
    # Find peak and off-peak hours
    hourly_intensity = {}
    for data in carbon_data:
        hour = data.timestamp.hour
        if hour not in hourly_intensity:
            hourly_intensity[hour] = []
        hourly_intensity[hour].append(data.grid_intensity or 342)
    
    avg_intensity = {}
    for hour, intensities in hourly_intensity.items():
        avg_intensity[hour] = sum(intensities) / len(intensities)
    
    if not avg_intensity:
        return None
    
    # Find peak and off-peak
    peak_hour = max(avg_intensity, key=avg_intensity.get)
    off_peak_hour = min(avg_intensity, key=avg_intensity.get)
    
    peak_intensity = avg_intensity[peak_hour]
    off_peak_intensity = avg_intensity[off_peak_hour]
    
    # If difference is significant, suggest time-shifting
    if peak_intensity > off_peak_intensity * 1.2:
        # Estimate savings: shift 20% of workload
        # Assume 500W average load
        power_shifted = 500 * 0.2
        hours_shifted = 8  # 8 hours of shifted workload
        kwh_shifted = (power_shifted * hours_shifted) / 1000
        
        carbon_saved_kg = (kwh_shifted * (peak_intensity - off_peak_intensity)) / 1000
        
        return {
            "title": "Time-Shift Workloads",
            "detail": f"Peak carbon intensity at {peak_hour}:00 ({peak_intensity:.0f} g CO₂/kWh). Off-peak at {off_peak_hour}:00 ({off_peak_intensity:.0f} g CO₂/kWh). Consider shifting batch jobs to off-peak hours.",
            "savings_kg": carbon_saved_kg,
            "type": "time_shift",
        }
    
    return None


def analyze_resource_optimization(db: Session) -> Optional[Dict]:
    """Analyze if resource optimization can reduce idle power.
    
    Returns suggestion if optimization would save carbon/cost.
    """
    nodes = db.query(Node).filter(Node.status == "active").all()
    
    if not nodes:
        return None
    
    from app.services.metrics import get_cpu_usage, get_memory_usage, get_disk_usage
    
    # Find underutilized nodes
    underutilized = []
    for node in nodes:
        cpu = get_cpu_usage(node)
        mem = get_memory_usage(node)
        disk = get_disk_usage(node)
        
        if cpu < 20 and mem < 30 and disk < 50:
            underutilized.append({
                "hostname": node.hostname,
                "cpu": cpu,
                "mem": mem,
                "disk": disk,
            })
    
    if len(underutilized) < 2:
        return None
    
    # Estimate savings from reducing idle power
    # Assume 50W idle power per node
    idle_power_saved = len(underutilized) * 50
    hours_per_day = 24
    kwh_per_day = (idle_power_saved * hours_per_day) / 1000
    carbon_saved_kg = (kwh_per_day * 342) / 1000
    
    node_list = ", ".join([n["hostname"] for n in underutilized[:3]])
    if len(underutilized) > 3:
        node_list += f", and {len(underutilized) - 3} more"
    
    return {
        "title": "Optimize Resource Usage",
        "detail": f"Found {len(underutilized)} underutilized nodes: {node_list}. Consider enabling power-saving modes or consolidating workloads.",
        "savings_kg": carbon_saved_kg,
        "type": "optimization",
    }


def generate_suggestions(db: Session) -> List[DemandSuggestionOut]:
    """Generate demand response suggestions."""
    suggestions = []
    now = datetime.utcnow()
    
    # Analyze consolidation
    consolidation = analyze_workload_consolidation(db)
    if consolidation:
        suggestion = DemandSuggestion(
            title=consolidation["title"],
            detail=consolidation["detail"],
            savings_kg=consolidation["savings_kg"],
            status="pending",
            created_at=now,
        )
        db.add(suggestion)
        suggestions.append(to_suggestion_out(suggestion))
    
    # Analyze time-shifting
    time_shift = analyze_time_shifting(db)
    if time_shift:
        suggestion = DemandSuggestion(
            title=time_shift["title"],
            detail=time_shift["detail"],
            savings_kg=time_shift["savings_kg"],
            status="pending",
            created_at=now,
        )
        db.add(suggestion)
        suggestions.append(to_suggestion_out(suggestion))
    
    # Analyze resource optimization
    optimization = analyze_resource_optimization(db)
    if optimization:
        suggestion = DemandSuggestion(
            title=optimization["title"],
            detail=optimization["detail"],
            savings_kg=optimization["savings_kg"],
            status="pending",
            created_at=now,
        )
        db.add(suggestion)
        suggestions.append(to_suggestion_out(suggestion))
    
    if suggestions:
        db.commit()
        audit_service.log_event(
            db, "system", "demand-response",
            f"Generated {len(suggestions)} demand response suggestions"
        )
    
    return suggestions


# ============================================================================
# SUGGESTION MANAGEMENT FUNCTIONS
# ============================================================================

def accept_suggestion(db: Session, suggestion_id: int, scheduled_time: Optional[str] = None) -> Optional[DemandSuggestionOut]:
    """Accept a demand response suggestion."""
    suggestion = db.query(DemandSuggestion).filter(DemandSuggestion.id == suggestion_id).first()
    if not suggestion:
        return None
    
    suggestion.status = "accepted"
    if scheduled_time:
        suggestion.scheduled_time = datetime.fromisoformat(scheduled_time)
    
    db.commit()
    db.refresh(suggestion)
    
    audit_service.log_event(
        db, "user", "you",
        f"Accepted demand response suggestion: {suggestion.title}"
    )
    
    return to_suggestion_out(suggestion)


def dismiss_suggestion(db: Session, suggestion_id: int) -> Optional[DemandSuggestionOut]:
    """Dismiss a demand response suggestion."""
    suggestion = db.query(DemandSuggestion).filter(DemandSuggestion.id == suggestion_id).first()
    if not suggestion:
        return None
    
    suggestion.status = "dismissed"
    db.commit()
    db.refresh(suggestion)
    
    audit_service.log_event(
        db, "user", "you",
        f"Dismissed demand response suggestion: {suggestion.title}"
    )
    
    return to_suggestion_out(suggestion)


def schedule_suggestion(db: Session, suggestion_id: int, scheduled_time: str) -> Optional[DemandSuggestionOut]:
    """Schedule a demand response suggestion for later."""
    suggestion = db.query(DemandSuggestion).filter(DemandSuggestion.id == suggestion_id).first()
    if not suggestion:
        return None
    
    suggestion.status = "scheduled"
    suggestion.scheduled_time = datetime.fromisoformat(scheduled_time)
    db.commit()
    db.refresh(suggestion)
    
    audit_service.log_event(
        db, "user", "you",
        f"Scheduled demand response suggestion: {suggestion.title} for {scheduled_time}"
    )
    
    return to_suggestion_out(suggestion)


# ============================================================================
# ANALYTICS FUNCTIONS
# ============================================================================

def get_demand_response_stats(db: Session) -> Dict:
    """Get demand response statistics."""
    all_suggestions = db.query(DemandSuggestion).all()
    
    pending = sum(1 for s in all_suggestions if s.status == "pending")
    accepted = sum(1 for s in all_suggestions if s.status == "accepted")
    dismissed = sum(1 for s in all_suggestions if s.status == "dismissed")
    scheduled = sum(1 for s in all_suggestions if s.status == "scheduled")
    
    total_savings = sum(s.savings_kg for s in all_suggestions if s.status in ("accepted", "scheduled"))
    
    return {
        "total_suggestions": len(all_suggestions),
        "pending": pending,
        "accepted": accepted,
        "dismissed": dismissed,
        "scheduled": scheduled,
        "total_potential_savings_kg": sum(s.savings_kg for s in all_suggestions),
        "accepted_savings_kg": total_savings,
    }


def ensure_default_suggestions(db: Session) -> None:
    """Ensure default suggestions exist (called on startup if DB already has data)."""
    # Check if we already have suggestions
    if db.query(DemandSuggestion).count() > 0:
        return
    
    # Generate initial suggestions
    generate_suggestions(db)
