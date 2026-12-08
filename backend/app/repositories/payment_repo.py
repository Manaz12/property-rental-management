from __future__ import annotations

from datetime import date
from typing import List, Optional, Tuple

from sqlalchemy import desc, extract, func, select
from sqlalchemy.orm import Session, joinedload

from app.models.lease import Lease
from app.models.payment import Payment
from app.models.property import Property


class PaymentRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, payment_id: int) -> Optional[Payment]:
        stmt = (
            select(Payment)
            .options(
                joinedload(Payment.lease).joinedload(Lease.property),
                joinedload(Payment.lease).joinedload(Lease.tenant),
            )
            .where(Payment.id == payment_id)
        )
        return self.db.scalar(stmt)

    def get_by_lease_and_month(self, lease_id: int, year: int, month: int) -> Optional[Payment]:
        stmt = select(Payment).where(
            Payment.lease_id == lease_id,
            extract("year", Payment.due_date) == year,
            extract("month", Payment.due_date) == month,
            Payment.status != "VOID",
        )
        return self.db.scalar(stmt)

    def list_payments(
        self,
        status: Optional[str] = None,
        month: Optional[str] = None,
        property_id: Optional[int] = None,
        tenant_id: Optional[int] = None,
        page: int = 1,
        page_size: int = 20,
        owner_id: Optional[int] = None,
    ) -> Tuple[List[Payment], int]:
        stmt = (
            select(Payment)
            .join(Payment.lease)
            .join(Lease.property)
            .options(
                joinedload(Payment.lease).joinedload(Lease.property),
                joinedload(Payment.lease).joinedload(Lease.tenant),
            )
        )
        count_stmt = select(func.count()).select_from(Payment).join(Payment.lease).join(Lease.property)

        filters = []
        if owner_id is not None:
            filters.append(Property.owner_id == owner_id)
        if status:
            filters.append(Payment.status == status)
        if month:
            # Expected format: YYYY-MM
            parts = month.split("-")
            if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
                filters.append(extract("year", Payment.due_date) == int(parts[0]))
                filters.append(extract("month", Payment.due_date) == int(parts[1]))
        if property_id:
            filters.append(Lease.property_id == property_id)
        if tenant_id:
            filters.append(Lease.tenant_id == tenant_id)

        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)

        total = self.db.scalar(count_stmt) or 0
        offset = (page - 1) * page_size
        items = list(
            self.db.scalars(
                stmt.order_by(desc(Payment.due_date), desc(Payment.id))
                .offset(offset)
                .limit(page_size)
            ).all()
        )
        return items, total

    def list_overdue_candidates(self, today: date, owner_id: Optional[int] = None) -> List[Payment]:
        stmt = (
            select(Payment)
            .join(Payment.lease)
            .join(Lease.property)
            .where(
                Payment.due_date < today,
                Payment.status.in_(["PENDING", "PARTIAL"]),
                Payment.amount_paid < Payment.amount_due,
            )
        )
        if owner_id is not None:
            stmt = stmt.where(Property.owner_id == owner_id)
        return list(self.db.scalars(stmt).all())

    def list_unpaid_for_reminders(self, owner_id: Optional[int] = None) -> List[Payment]:
        stmt = (
            select(Payment)
            .join(Payment.lease)
            .join(Lease.property)
            .options(
                joinedload(Payment.lease).joinedload(Lease.property),
                joinedload(Payment.lease).joinedload(Lease.tenant),
            )
            .where(
                Payment.status.in_(["PENDING", "PARTIAL", "OVERDUE"]),
                Payment.amount_paid < Payment.amount_due,
            )
        )
        if owner_id is not None:
            stmt = stmt.where(Property.owner_id == owner_id)
        return list(self.db.scalars(stmt).all())

    def list_by_tenant(self, tenant_id: int) -> List[Payment]:
        stmt = (
            select(Payment)
            .join(Payment.lease)
            .where(Lease.tenant_id == tenant_id, Payment.status != "VOID")
            .order_by(desc(Payment.due_date))
        )
        return list(self.db.scalars(stmt).all())

    def create(self, payment: Payment) -> Payment:
        self.db.add(payment)
        self.db.commit()
        self.db.refresh(payment)
        return self.get_by_id(payment.id)  # type: ignore[return-value]

    def update(self, payment: Payment) -> Payment:
        self.db.add(payment)
        self.db.commit()
        self.db.refresh(payment)
        return self.get_by_id(payment.id)  # type: ignore[return-value]
