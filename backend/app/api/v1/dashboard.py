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
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> DashboardOverviewResponse:
    return DashboardService(db).get_overview(owner_id=admin.id)


@router.get(
    "/collection-trend",
    response_model=List[CollectionTrendPoint],
    summary="Get monthly expected vs collected rent trend",
)
def get_collection_trend(
    months: int = Query(default=6, ge=3, le=12),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> List[CollectionTrendPoint]:
    return DashboardService(db).get_collection_trend(months=months, owner_id=admin.id)


@router.get(
    "/ageing",
    response_model=List[AgeingBucket],
    summary="Get overdue ageing buckets",
)
def get_ageing_buckets(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> List[AgeingBucket]:
    return DashboardService(db).get_ageing_buckets(owner_id=admin.id)


@router.post(
    "/clear-data",
    response_model=MessageResponse,
    summary="Clear current user's portfolio data",
    description="Deletes properties and tenants (plus cascading leases, payments, reminders) owned by the current admin.",
)
def clear_workspace_data(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> MessageResponse:
    db.execute(delete(Tenant).where(Tenant.owner_id == admin.id))
    db.execute(delete(Property).where(Property.owner_id == admin.id))
    db.commit()
    return MessageResponse(message="Workspace data cleared. You can now add your own properties and tenants.")
