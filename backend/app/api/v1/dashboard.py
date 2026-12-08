from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.db.session import get_db
from app.models.user import User
from app.schemas.dashboard import (
    AgeingBucket,
    CollectionTrendPoint,
    DashboardOverviewResponse,
)
from app.services.dashboard_service import DashboardService

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get(
    "/summary",
    response_model=DashboardOverviewResponse,
    summary="Get dashboard KPIs and overview lists",
)
def get_dashboard_summary(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> DashboardOverviewResponse:
    return DashboardService(db).get_overview()


@router.get(
    "/collection-trend",
    response_model=List[CollectionTrendPoint],
    summary="Get monthly expected vs collected rent trend",
)
def get_collection_trend(
    months: int = Query(default=6, ge=3, le=12),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> List[CollectionTrendPoint]:
    return DashboardService(db).get_collection_trend(months=months)


@router.get(
    "/ageing",
    response_model=List[AgeingBucket],
    summary="Get overdue ageing buckets",
)
def get_ageing_buckets(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> List[AgeingBucket]:
    return DashboardService(db).get_ageing_buckets()
