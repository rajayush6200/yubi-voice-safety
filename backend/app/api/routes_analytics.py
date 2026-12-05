"""Dashboard analytics and report export routes."""

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from backend.app.core.security import AuthenticatedUser, get_current_user
from backend.app.database.session import get_db
from backend.app.schemas.schemas import DashboardMetricsOut
from backend.app.services.analytics_service import (
    build_evaluation_csv,
    build_evaluation_report,
    get_dashboard_metrics,
)

router = APIRouter(tags=["Analytics & Reports"])


@router.get("/analytics/dashboard", response_model=DashboardMetricsOut)
def dashboard_metrics(
    db: Session = Depends(get_db),
    _user: AuthenticatedUser = Depends(get_current_user),
) -> DashboardMetricsOut:
    return get_dashboard_metrics(db)


@router.get("/reports/export")
def export_report(
    format: str = Query(default="json", pattern="^(json|csv)$"),
    db: Session = Depends(get_db),
    _user: AuthenticatedUser = Depends(get_current_user),
):
    if format == "csv":
        csv_content = build_evaluation_csv(db)
        return Response(
            content=csv_content,
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=yubi_safety_report.csv"},
        )
    return build_evaluation_report(db)
