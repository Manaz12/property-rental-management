from __future__ import annotations

from datetime import date
from typing import List, Optional

from pydantic import BaseModel


class DashboardSummary(BaseModel):
    total_properties: int
    occupied_properties: int
    available_properties: int
    maintenance_properties: int
    occupancy_rate: float
    active_tenants: int
    rent_collected_this_month: float
    expected_rent_this_month: float
    outstanding_dues: float
    overdue_count: int


class CollectionTrendPoint(BaseModel):
    month: str
    expected: float
    collected: float


class OccupancyByTypePoint(BaseModel):
    property_type: str
    total: int
    occupied: int


class AgeingBucket(BaseModel):
    bucket: str
    count: int
    amount: float


class UpcomingDueItem(BaseModel):
    payment_id: int
    tenant_id: int
    tenant_name: str
    property_title: str
    due_date: date
    amount_remaining: float
    status: str


class RecentPaymentItem(BaseModel):
    payment_id: int
    tenant_name: str
    property_title: str
    amount_paid: float
    paid_date: Optional[date]
    method: Optional[str]
    status: str


class LatePayerItem(BaseModel):
    tenant_id: int
    tenant_name: str
    overdue_count: int
    total_overdue_amount: float
    risk_level: str


class DashboardOverviewResponse(BaseModel):
    summary: DashboardSummary
    occupancy_by_type: List[OccupancyByTypePoint]
    upcoming_dues: List[UpcomingDueItem]
    recent_payments: List[RecentPaymentItem]
    top_late_payers: List[LatePayerItem]
