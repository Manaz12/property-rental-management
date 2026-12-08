from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from typing import Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.lease import Lease
from app.models.payment import Payment
from app.models.property import Property
from app.schemas.dashboard import (
    AgeingBucket,
    CollectionTrendPoint,
    DashboardOverviewResponse,
    DashboardSummary,
    LatePayerItem,
    OccupancyByTypePoint,
    RecentPaymentItem,
    UpcomingDueItem,
)


class DashboardService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_overview(self, owner_id: Optional[int] = None) -> DashboardOverviewResponse:
        today = date.today()
        prop_stmt = select(Property)
        lease_stmt = select(Lease).join(Lease.property).where(Lease.status == "ACTIVE")
        pay_stmt = (
            select(Payment)
            .join(Payment.lease)
            .join(Lease.property)
            .options(
                joinedload(Payment.lease).joinedload(Lease.property),
                joinedload(Payment.lease).joinedload(Lease.tenant),
            )
            .where(Payment.status != "VOID")
        )
        if owner_id is not None:
            prop_stmt = prop_stmt.where(Property.owner_id == owner_id)
            lease_stmt = lease_stmt.where(Property.owner_id == owner_id)
            pay_stmt = pay_stmt.where(Property.owner_id == owner_id)

        properties = list(self.db.scalars(prop_stmt).all())
        active_leases = list(self.db.scalars(lease_stmt).all())
        payments = list(self.db.scalars(pay_stmt).all())

        total_props = len(properties)
        occupied_props = sum(1 for p in properties if p.status == "OCCUPIED")
        available_props = sum(1 for p in properties if p.status == "AVAILABLE")
        maintenance_props = sum(1 for p in properties if p.status == "MAINTENANCE")
        occupancy_rate = round((occupied_props / total_props) * 100.0, 1) if total_props else 0.0

        active_tenants = len({l.tenant_id for l in active_leases})

        rent_collected_this_month = 0.0
        expected_rent_this_month = 0.0
        outstanding_dues = 0.0
        overdue_count = 0

        for p in payments:
            if p.due_date.year == today.year and p.due_date.month == today.month:
                expected_rent_this_month += p.amount_due
                rent_collected_this_month += p.amount_paid
            if p.status in ("PENDING", "PARTIAL", "OVERDUE"):
                outstanding_dues += max(0.0, p.amount_due - p.amount_paid)
            if p.status == "OVERDUE":
                overdue_count += 1

        summary = DashboardSummary(
            total_properties=total_props,
            occupied_properties=occupied_props,
            available_properties=available_props,
            maintenance_properties=maintenance_props,
            occupancy_rate=occupancy_rate,
            active_tenants=active_tenants,
            rent_collected_this_month=round(rent_collected_this_month, 2),
            expected_rent_this_month=round(expected_rent_this_month, 2),
            outstanding_dues=round(outstanding_dues, 2),
            overdue_count=overdue_count,
        )

        # Occupancy by property type
        by_type: Dict[str, Dict[str, int]] = defaultdict(lambda: {"total": 0, "occupied": 0})
        for prop in properties:
            by_type[prop.property_type]["total"] += 1
            if prop.status == "OCCUPIED":
                by_type[prop.property_type]["occupied"] += 1
        occupancy_by_type = [
            OccupancyByTypePoint(
                property_type=ptype,
                total=counts["total"],
                occupied=counts["occupied"],
            )
            for ptype, counts in sorted(by_type.items())
        ]

        # Upcoming dues (next 14 days or overdue unpaid)
        upcoming_candidates = [
            p
            for p in payments
            if p.status in ("PENDING", "PARTIAL", "OVERDUE")
            and p.amount_paid < p.amount_due
            and p.due_date <= today + timedelta(days=14)
        ]
        upcoming_candidates.sort(key=lambda x: x.due_date)
        upcoming_dues = [
            UpcomingDueItem(
                payment_id=p.id,
                tenant_id=p.lease.tenant_id,
                tenant_name=p.lease.tenant.full_name,
                property_title=p.lease.property.title,
                due_date=p.due_date,
                amount_remaining=round(max(0.0, p.amount_due - p.amount_paid), 2),
                status=p.status,
            )
            for p in upcoming_candidates[:6]
        ]

        # Recent payments
        paid_list = [p for p in payments if p.amount_paid > 0]
        paid_list.sort(key=lambda x: x.paid_date or x.due_date, reverse=True)
        recent_payments = [
            RecentPaymentItem(
                payment_id=p.id,
                tenant_name=p.lease.tenant.full_name,
                property_title=p.lease.property.title,
                amount_paid=round(p.amount_paid, 2),
                paid_date=p.paid_date,
                method=p.method,
                status=p.status,
            )
            for p in paid_list[:6]
        ]

        # Top late payers
        late_map: Dict[int, Dict[str, object]] = {}
        for p in payments:
            if p.status == "OVERDUE":
                t = p.lease.tenant
                if t.id not in late_map:
                    late_map[t.id] = {
                        "tenant_id": t.id,
                        "tenant_name": t.full_name,
                        "overdue_count": 0,
                        "total_overdue_amount": 0.0,
                    }
                late_map[t.id]["overdue_count"] = int(late_map[t.id]["overdue_count"]) + 1
                late_map[t.id]["total_overdue_amount"] = float(
                    late_map[t.id]["total_overdue_amount"]
                ) + max(0.0, p.amount_due - p.amount_paid)

        top_late_payers: List[LatePayerItem] = []
        for item in sorted(
            late_map.values(),
            key=lambda x: float(x["total_overdue_amount"]),
            reverse=True,
        )[:5]:
            count = int(item["overdue_count"])
            risk = "HIGH" if count >= 2 else "MEDIUM"
            top_late_payers.append(
                LatePayerItem(
                    tenant_id=int(item["tenant_id"]),
                    tenant_name=str(item["tenant_name"]),
                    overdue_count=count,
                    total_overdue_amount=round(float(item["total_overdue_amount"]), 2),
                    risk_level=risk,
                )
            )

        return DashboardOverviewResponse(
            summary=summary,
            occupancy_by_type=occupancy_by_type,
            upcoming_dues=upcoming_dues,
            recent_payments=recent_payments,
            top_late_payers=top_late_payers,
        )

    def get_collection_trend(
        self, months: int = 6, owner_id: Optional[int] = None
    ) -> List[CollectionTrendPoint]:
        today = date.today()
        stmt = select(Payment).join(Payment.lease).join(Lease.property).where(Payment.status != "VOID")
        if owner_id is not None:
            stmt = stmt.where(Property.owner_id == owner_id)
        payments = list(self.db.scalars(stmt).all())

        # Build ordered list of last N months
        month_keys: List[str] = []
        y, m = today.year, today.month
        for _ in range(months):
            month_keys.append(f"{y:04d}-{m:02d}")
            m -= 1
            if m == 0:
                m = 12
                y -= 1
        month_keys.reverse()

        agg: Dict[str, Dict[str, float]] = {
            k: {"expected": 0.0, "collected": 0.0} for k in month_keys
        }
        for p in payments:
            k = f"{p.due_date.year:04d}-{p.due_date.month:02d}"
            if k in agg:
                agg[k]["expected"] += p.amount_due
                agg[k]["collected"] += p.amount_paid

        return [
            CollectionTrendPoint(
                month=k,
                expected=round(agg[k]["expected"], 2),
                collected=round(agg[k]["collected"], 2),
            )
            for k in month_keys
        ]

    def get_ageing_buckets(self, owner_id: Optional[int] = None) -> List[AgeingBucket]:
        today = date.today()
        stmt = (
            select(Payment)
            .join(Payment.lease)
            .join(Lease.property)
            .where(
                Payment.status.in_(["OVERDUE", "PARTIAL"]),
                Payment.due_date < today,
                Payment.amount_paid < Payment.amount_due,
            )
        )
        if owner_id is not None:
            stmt = stmt.where(Property.owner_id == owner_id)
        overdue_payments = list(self.db.scalars(stmt).all())

        buckets = {
            "1-7 days": {"count": 0, "amount": 0.0},
            "8-30 days": {"count": 0, "amount": 0.0},
            "31-60 days": {"count": 0, "amount": 0.0},
            "60+ days": {"count": 0, "amount": 0.0},
        }
        for p in overdue_payments:
            days = (today - p.due_date).days
            remaining = max(0.0, p.amount_due - p.amount_paid)
            if days <= 7:
                key = "1-7 days"
            elif days <= 30:
                key = "8-30 days"
            elif days <= 60:
                key = "31-60 days"
            else:
                key = "60+ days"
            buckets[key]["count"] += 1
            buckets[key]["amount"] += remaining

        return [
            AgeingBucket(
                bucket=name,
                count=int(vals["count"]),
                amount=round(float(vals["amount"]), 2),
            )
            for name, vals in buckets.items()
        ]
