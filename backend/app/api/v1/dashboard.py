from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, Query
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.db.session import get_db
from app.models.lease import Lease
from app.models.payment import Payment
from app.models.property import Property
from app.models.reminder import Reminder
from app.models.tenant import Tenant
from app.models.user import User
from app.schemas.common import MessageResponse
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


@router.post(
    "/clear-data",
    response_model=MessageResponse,
    summary="Clear all sample/portfolio data",
    description="Deletes all reminders, payments, leases, tenants, and properties while preserving user accounts.",
)
def clear_workspace_data(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> MessageResponse:
    db.execute(delete(Reminder))
    db.execute(delete(Payment))
    db.execute(delete(Lease))
    db.execute(delete(Tenant))
    db.execute(delete(Property))
    db.commit()
    return MessageResponse(message="All sample data cleared. You can now add your own properties and tenants.")
