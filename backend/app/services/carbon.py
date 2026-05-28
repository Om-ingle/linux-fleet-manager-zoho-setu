"""Carbon accounting: power estimation and CO₂ calculation."""
import logging
import os
from datetime import datetime, timedelta
from typing import List, Optional

import requests
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import CarbonData, CarbonRecommendation, GridIntensityCache, Node, NodePowerProfile
from app.schemas import CarbonHistoryOut, CarbonPoint, CarbonSummaryOut, NodeCarbon
from app.services.metrics import get_cpu_usage, get_memory_usage
from app.utils import isoformat, node_id_str

logger = logging.getLogger(__name__)

DEFAULT_GRID_INTENSITY = int(os.getenv("GRID_INTENSITY", "342"))
DEFAULT_REGION = os.getenv("CARBON_REGION", "IN-WE")
ELECTRICITYMAP_TOKEN = os.getenv("ELECTRICITYMAP_TOKEN", "")
GRID_INTENSITY_CACHE_TTL_HOURS = 1


def get_or_create_node_power_profile(db: Session, node: Node) -> NodePowerProfile:
    """Get or create a power profile for a node with default values."""
    profile = db.query(NodePowerProfile).filter(NodePowerProfile.node_id == node.id).first()
    if not profile:
        profile = NodePowerProfile(
            node_id=node.id,
            cpu_cores=4,
            cpu_tdp=95.0,
            ram_gb=16,
            ram_tdp=10.0,
            disk_gb=500,
            disk_tdp=5.0,
            base_power_watts=15.0,
        )
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile


def estimate_power_accurate(
    db: Session, node: Node, cpu: float, memory: float, disk: float = 0.0
) -> float:
    """Estimate power based on hardware specs and utilization.
    
    Formula: Power = Base + (CPU% * CPU_TDP) + (Mem% * Mem_TDP) + (Disk% * Disk_TDP)
    
    Args:
        db: Database session
        node: Node object
        cpu: CPU utilization percentage (0-100)
        memory: Memory utilization percentage (0-100)
        disk: Disk I/O utilization percentage (0-100)
    
    Returns:
        Power in watts (typically 0-500 for servers)
    """
    profile = get_or_create_node_power_profile(db, node)
    
    # Calculate power components
    base_power = profile.base_power_watts
    cpu_power = (cpu / 100.0) * profile.cpu_tdp
    mem_power = (memory / 100.0) * profile.ram_tdp
    disk_power = (disk / 100.0) * profile.disk_tdp
    
    total_power = base_power + cpu_power + mem_power + disk_power
    
    # Clamp to reasonable range (0-500W for typical servers)
    return max(0.0, min(500.0, total_power))


def estimate_power_watts(node: Node, cpu: float, memory: float) -> float:
    """Legacy power estimation (TDP heuristic) - kept for backward compatibility."""
    tdp = 95.0
    base = 15.0
    cpu_power = (cpu / 100.0) * tdp
    mem_power = (memory / 100.0) * 10.0
    return base + cpu_power + mem_power


def get_grid_intensity_cached(db: Session, region: str = DEFAULT_REGION) -> int:
    """Get grid intensity from cache or API with 1-hour TTL.
    
    Args:
        db: Database session
        region: Region code (e.g., 'IN-WE')
    
    Returns:
        Grid intensity in g CO₂/kWh
    """
    now = datetime.utcnow()
    
    # Check cache
    cache_entry = db.query(GridIntensityCache).filter(
        GridIntensityCache.region == region
    ).first()
    
    if cache_entry and cache_entry.expires_at > now:
        logger.debug(f"Grid intensity cache hit for {region}: {cache_entry.intensity}")
        return cache_entry.intensity
    
    # Cache miss or expired - fetch from API
    intensity = _fetch_grid_intensity_from_api(region)
    
    # Update cache
    if cache_entry:
        cache_entry.intensity = intensity
        cache_entry.cached_at = now
        cache_entry.expires_at = now + timedelta(hours=GRID_INTENSITY_CACHE_TTL_HOURS)
    else:
        cache_entry = GridIntensityCache(
            region=region,
            intensity=intensity,
            cached_at=now,
            expires_at=now + timedelta(hours=GRID_INTENSITY_CACHE_TTL_HOURS),
        )
        db.add(cache_entry)
    
    db.commit()
    logger.debug(f"Grid intensity cache updated for {region}: {intensity}")
    return intensity


def _fetch_grid_intensity_from_api(region: str) -> int:
    """Fetch grid intensity from ElectricityMap API with fallback."""
    if not ELECTRICITYMAP_TOKEN:
        logger.debug(f"No ElectricityMap token, using default for {region}")
        return DEFAULT_GRID_INTENSITY
    
    try:
        resp = requests.get(
            "https://api.electricitymap.org/v3/carbon-intensity/latest",
            params={"zone": region},
            headers={"auth-token": ELECTRICITYMAP_TOKEN},
            timeout=5,
        )
        resp.raise_for_status()
        data = resp.json()
        intensity = int(data.get("carbonIntensity", DEFAULT_GRID_INTENSITY))
        logger.info(f"Fetched grid intensity for {region}: {intensity}")
        return intensity
    except Exception as exc:
        logger.warning(f"Grid intensity API failed for {region}: {exc}, using default")
        return DEFAULT_GRID_INTENSITY


def get_grid_intensity(region: str = DEFAULT_REGION) -> int:
    """Legacy function - kept for backward compatibility."""
    if not ELECTRICITYMAP_TOKEN:
        return DEFAULT_GRID_INTENSITY
    try:
        resp = requests.get(
            "https://api.electricitymap.org/v3/carbon-intensity/latest",
            params={"zone": region},
            headers={"auth-token": ELECTRICITYMAP_TOKEN},
            timeout=5,
        )
        resp.raise_for_status()
        data = resp.json()
        return int(data.get("carbonIntensity", DEFAULT_GRID_INTENSITY))
    except Exception as exc:
        logger.debug("Grid intensity API failed: %s", exc)
        return DEFAULT_GRID_INTENSITY


def calculate_kg_co2(power_watts: float, grid_intensity: int, hours: float = 1.0) -> float:
    kw = power_watts / 1000.0
    return (kw * grid_intensity * hours) / 1000.0


def record_node_carbon(db: Session, node: Node, cpu: float, memory: float) -> CarbonData:
    """Record carbon data for a node using accurate power estimation."""
    region = node.region or DEFAULT_REGION
    intensity = get_grid_intensity_cached(db, region)
    power = estimate_power_accurate(db, node, cpu, memory)
    kg = calculate_kg_co2(power, intensity, hours=1.0)
    row = CarbonData(
        node_id=node.id,
        timestamp=datetime.utcnow(),
        kg_co2=kg,
        power_watts=power,
        grid_intensity=intensity,
        region=region,
    )
    db.add(row)
    db.commit()
    return row


def calculate_carbon_trend(db: Session, days: int = 7) -> dict:
    """Calculate carbon trends and statistics.
    
    Args:
        db: Database session
        days: Number of days to analyze
    
    Returns:
        Dictionary with trend data
    """
    now = datetime.utcnow()
    start_date = now - timedelta(days=days)
    
    # Get daily totals
    daily_data = (
        db.query(
            func.date(CarbonData.timestamp).label("date"),
            func.sum(CarbonData.kg_co2).label("total_kg"),
        )
        .filter(CarbonData.timestamp >= start_date)
        .group_by(func.date(CarbonData.timestamp))
        .order_by(func.date(CarbonData.timestamp))
        .all()
    )
    
    daily_totals = [{"date": str(date), "kg": round(float(kg or 0), 2)} for date, kg in daily_data]
    
    # Calculate trend (rising, stable, falling)
    if len(daily_totals) >= 2:
        first_half_avg = sum(d["kg"] for d in daily_totals[:len(daily_totals)//2]) / max(1, len(daily_totals)//2)
        second_half_avg = sum(d["kg"] for d in daily_totals[len(daily_totals)//2:]) / max(1, len(daily_totals) - len(daily_totals)//2)
        
        if second_half_avg > first_half_avg * 1.1:
            trend = "rising"
        elif second_half_avg < first_half_avg * 0.9:
            trend = "falling"
        else:
            trend = "stable"
    else:
        trend = "insufficient_data"
    
    # Get per-node breakdown
    per_node_data = (
        db.query(
            Node.id,
            Node.hostname,
            func.sum(CarbonData.kg_co2).label("total_kg"),
            func.count(CarbonData.id).label("data_points"),
        )
        .join(CarbonData, CarbonData.node_id == Node.id)
        .filter(CarbonData.timestamp >= start_date)
        .group_by(Node.id, Node.hostname)
        .order_by(func.sum(CarbonData.kg_co2).desc())
        .all()
    )
    
    per_node = [
        {
            "node_id": node_id_str(nid),
            "hostname": hostname,
            "total_kg": round(float(kg or 0), 2),
            "data_points": data_points,
        }
        for nid, hostname, kg, data_points in per_node_data
    ]
    
    # Calculate carbon intensity (kg CO₂ per node per day)
    total_nodes = len(per_node)
    total_kg = sum(d["total_kg"] for d in per_node)
    avg_intensity = round(total_kg / max(1, total_nodes * days), 2) if total_nodes > 0 else 0.0
    
    return {
        "daily_totals": daily_totals,
        "trend": trend,
        "per_node": per_node,
        "carbon_intensity_kg_per_node_per_day": avg_intensity,
        "total_kg": round(total_kg, 2),
        "days_analyzed": days,
    }


def generate_recommendations(db: Session) -> List[CarbonRecommendation]:
    """Generate carbon reduction recommendations.
    
    Returns:
        List of recommendations
    """
    recommendations = []
    now = datetime.utcnow()
    
    # Get trend data
    trend_data = calculate_carbon_trend(db, days=7)
    
    # Recommendation 1: Workload consolidation
    if len(trend_data["per_node"]) > 1:
        underutilized = [n for n in trend_data["per_node"] if n["total_kg"] < 0.5]
        if len(underutilized) >= 2:
            savings = sum(n["total_kg"] for n in underutilized) * 0.3  # 30% savings estimate
            rec = CarbonRecommendation(
                title="Consolidate Workloads",
                description=f"Move workloads from {len(underutilized)} underutilized nodes to reduce idle power",
                recommendation_type="consolidation",
                potential_savings_kg=round(savings, 2),
                status="pending",
            )
            recommendations.append(rec)
    
    # Recommendation 2: Time-shifting
    if trend_data["trend"] == "rising":
        savings = trend_data["total_kg"] * 0.15  # 15% savings estimate
        rec = CarbonRecommendation(
            title="Time-Shift Workloads",
            description="Run non-critical jobs during low-carbon hours (typically early morning)",
            recommendation_type="time_shift",
            potential_savings_kg=round(savings, 2),
            status="pending",
        )
        recommendations.append(rec)
    
    # Recommendation 3: Resource optimization
    if trend_data["carbon_intensity_kg_per_node_per_day"] > 1.0:
        savings = trend_data["total_kg"] * 0.2  # 20% savings estimate
        rec = CarbonRecommendation(
            title="Optimize Resource Usage",
            description="Reduce idle power by optimizing CPU frequency scaling and memory management",
            recommendation_type="optimization",
            potential_savings_kg=round(savings, 2),
            status="pending",
        )
        recommendations.append(rec)
    
    # Store recommendations in DB
    for rec in recommendations:
        existing = db.query(CarbonRecommendation).filter(
            CarbonRecommendation.title == rec.title,
            CarbonRecommendation.status == "pending",
        ).first()
        if not existing:
            db.add(rec)
    
    db.commit()
    return recommendations


def _parse_range(range_str: str) -> timedelta:
    mapping = {"24h": timedelta(hours=24), "7d": timedelta(days=7), "30d": timedelta(days=30)}
    return mapping.get(range_str, timedelta(hours=24))


def get_carbon_summary(db: Session, nodes: List[Node]) -> CarbonSummaryOut:
    now = datetime.utcnow()
    today_start = datetime(now.year, now.month, now.day)
    yesterday_start = today_start - timedelta(days=1)

    today_kg = (
        db.query(func.coalesce(func.sum(CarbonData.kg_co2), 0.0))
        .filter(CarbonData.timestamp >= today_start)
        .scalar()
        or 0.0
    )
    yesterday_kg = (
        db.query(func.coalesce(func.sum(CarbonData.kg_co2), 0.0))
        .filter(CarbonData.timestamp >= yesterday_start, CarbonData.timestamp < today_start)
        .scalar()
        or 0.0
    )

    if today_kg == 0 and nodes:
        for node in nodes:
            cpu = get_cpu_usage(node)
            mem = get_memory_usage(node)
            record_node_carbon(db, node, cpu, mem)
        today_kg = (
            db.query(func.coalesce(func.sum(CarbonData.kg_co2), 0.0))
            .filter(CarbonData.timestamp >= today_start)
            .scalar()
            or 0.0
        )

    series_start = now - timedelta(hours=24)
    hourly = (
        db.query(
            func.strftime("%Y-%m-%dT%H:00:00Z", CarbonData.timestamp).label("hour"),
            func.sum(CarbonData.kg_co2).label("kg"),
        )
        .filter(CarbonData.timestamp >= series_start)
        .group_by("hour")
        .order_by("hour")
        .all()
    )
    series = [CarbonPoint(t=h, kg=round(float(kg or 0), 2)) for h, kg in hourly]

    per_node_rows = (
        db.query(Node.id, Node.hostname, func.sum(CarbonData.kg_co2))
        .join(CarbonData, CarbonData.node_id == Node.id)
        .filter(CarbonData.timestamp >= today_start)
        .group_by(Node.id, Node.hostname)
        .order_by(func.sum(CarbonData.kg_co2).desc())
        .all()
    )
    per_node = [
        NodeCarbon(nodeId=node_id_str(nid), hostname=hostname, kg=round(float(kg or 0), 2))
        for nid, hostname, kg in per_node_rows
    ]

    return CarbonSummaryOut(
        todayKg=round(float(today_kg), 2),
        yesterdayKg=round(float(yesterday_kg), 2),
        gridIntensity=get_grid_intensity(DEFAULT_REGION),
        region=DEFAULT_REGION,
        series=series,
        perNode=per_node,
    )


def get_carbon_history(db: Session, range_str: str = "7d") -> CarbonHistoryOut:
    since = datetime.utcnow() - _parse_range(range_str)
    rows = (
        db.query(
            func.strftime("%Y-%m-%dT%H:00:00Z", CarbonData.timestamp).label("hour"),
            func.sum(CarbonData.kg_co2).label("kg"),
        )
        .filter(CarbonData.timestamp >= since)
        .group_by("hour")
        .order_by("hour")
        .all()
    )
    series = [CarbonPoint(t=h, kg=round(float(kg or 0), 2)) for h, kg in rows]

    per_node_rows = (
        db.query(Node.id, Node.hostname, func.sum(CarbonData.kg_co2))
        .join(CarbonData, CarbonData.node_id == Node.id)
        .filter(CarbonData.timestamp >= since)
        .group_by(Node.id, Node.hostname)
        .all()
    )
    per_node = [
        NodeCarbon(nodeId=node_id_str(nid), hostname=hostname, kg=round(float(kg or 0), 2))
        for nid, hostname, kg in per_node_rows
    ]
    return CarbonHistoryOut(series=series, perNode=per_node)


def export_carbon_csv(db: Session, range_str: str = "7d") -> str:
    history = get_carbon_history(db, range_str)
    lines = ["hour,kg_co2"]
    for point in history.series:
        lines.append(f"{point.t},{point.kg}")
    return "\n".join(lines) + "\n"


def export_carbon_pdf(db: Session, range_str: str = "7d") -> bytes:
    """Generate a PDF report with carbon data.
    
    Args:
        db: Database session
        range_str: Time range ('24h', '7d', '30d')
    
    Returns:
        PDF file as bytes
    """
    from io import BytesIO
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
    
    # Get data
    history = get_carbon_history(db, range_str)
    trend_data = calculate_carbon_trend(db, days=int(range_str.rstrip('dh')))
    recommendations = db.query(CarbonRecommendation).filter(
        CarbonRecommendation.status == "pending"
    ).all()
    
    # Create PDF
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, topMargin=0.5*inch, bottomMargin=0.5*inch)
    story = []
    styles = getSampleStyleSheet()
    
    # Title
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#1f2937'),
        spaceAfter=30,
        alignment=TA_CENTER,
    )
    story.append(Paragraph("Carbon Accounting Report", title_style))
    story.append(Spacer(1, 0.2*inch))
    
    # Summary section
    summary_style = ParagraphStyle(
        'SummaryStyle',
        parent=styles['Heading2'],
        fontSize=14,
        textColor=colors.HexColor('#374151'),
        spaceAfter=12,
    )
    story.append(Paragraph("Summary", summary_style))
    
    summary_data = [
        ["Metric", "Value"],
        ["Total CO₂ (kg)", f"{trend_data['total_kg']:.2f}"],
        ["Days Analyzed", str(trend_data['days_analyzed'])],
        ["Trend", trend_data['trend'].capitalize()],
        ["Carbon Intensity (kg/node/day)", f"{trend_data['carbon_intensity_kg_per_node_per_day']:.2f}"],
    ]
    
    summary_table = Table(summary_data, colWidths=[3*inch, 2*inch])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e5e7eb')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 11),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
    ]))
    story.append(summary_table)
    story.append(Spacer(1, 0.3*inch))
    
    # Per-node breakdown
    story.append(Paragraph("Per-Node Breakdown", summary_style))
    
    node_data = [["Node", "Hostname", "Total CO₂ (kg)"]]
    for node in trend_data['per_node'][:10]:  # Top 10 nodes
        node_data.append([
            node['node_id'],
            node['hostname'],
            f"{node['total_kg']:.2f}",
        ])
    
    node_table = Table(node_data, colWidths=[1.5*inch, 2*inch, 1.5*inch])
    node_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e5e7eb')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.lightgrey),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
    ]))
    story.append(node_table)
    story.append(Spacer(1, 0.3*inch))
    
    # Recommendations
    if recommendations:
        story.append(PageBreak())
        story.append(Paragraph("Carbon Reduction Recommendations", summary_style))
        
        for i, rec in enumerate(recommendations[:5], 1):  # Top 5 recommendations
            rec_title = ParagraphStyle(
                f'RecTitle{i}',
                parent=styles['Normal'],
                fontSize=11,
                textColor=colors.HexColor('#1f2937'),
                spaceAfter=6,
                fontName='Helvetica-Bold',
            )
            story.append(Paragraph(f"{i}. {rec.title}", rec_title))
            
            rec_desc = ParagraphStyle(
                f'RecDesc{i}',
                parent=styles['Normal'],
                fontSize=10,
                textColor=colors.HexColor('#4b5563'),
                spaceAfter=3,
                leftIndent=0.2*inch,
            )
            story.append(Paragraph(rec.description, rec_desc))
            
            savings_text = f"Potential Savings: {rec.potential_savings_kg:.2f} kg CO₂"
            story.append(Paragraph(savings_text, rec_desc))
            story.append(Spacer(1, 0.15*inch))
    
    # Build PDF
    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()
