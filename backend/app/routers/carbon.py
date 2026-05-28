from fastapi import APIRouter, Depends, Query
from fastapi.responses import PlainTextResponse, StreamingResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Node
from app.schemas import CarbonHistoryOut, CarbonSummaryOut
from app.services import carbon as carbon_service

router = APIRouter()


@router.get("/summary", response_model=CarbonSummaryOut)
def carbon_summary(db: Session = Depends(get_db)):
    nodes = db.query(Node).all()
    return carbon_service.get_carbon_summary(db, nodes)


@router.get("/history", response_model=CarbonHistoryOut)
def carbon_history(range: str = Query("7d", alias="range"), db: Session = Depends(get_db)):
    return carbon_service.get_carbon_history(db, range)


@router.get("/export")
def carbon_export(range: str = Query("7d"), db: Session = Depends(get_db)):
    csv_data = carbon_service.export_carbon_csv(db, range)
    return PlainTextResponse(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="carbon-{range}.csv"'},
    )


@router.get("/trend")
def carbon_trend(days: int = Query(7), db: Session = Depends(get_db)):
    """Get carbon trend analysis."""
    return carbon_service.calculate_carbon_trend(db, days)


@router.get("/recommendations")
def carbon_recommendations(db: Session = Depends(get_db)):
    """Get carbon reduction recommendations."""
    recommendations = carbon_service.generate_recommendations(db)
    return {
        "recommendations": [
            {
                "id": r.id,
                "title": r.title,
                "description": r.description,
                "type": r.recommendation_type,
                "potential_savings_kg": r.potential_savings_kg,
                "status": r.status,
            }
            for r in recommendations
        ]
    }


@router.get("/export-pdf")
def carbon_export_pdf(range: str = Query("7d"), db: Session = Depends(get_db)):
    """Export carbon report as PDF."""
    pdf_data = carbon_service.export_carbon_pdf(db, range)
    return StreamingResponse(
        iter([pdf_data]),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="carbon-report-{range}.pdf"'},
    )
