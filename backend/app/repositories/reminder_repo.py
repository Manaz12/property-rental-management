from __future__ import annotations

from typing import List, Optional, Tuple

from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session, joinedload

from app.models.lease import Lease
from app.models.payment import Payment
from app.models.property import Property
from app.models.reminder import Reminder


class ReminderRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, reminder_id: int) -> Optional[Reminder]:
        stmt = (
            select(Reminder)
            .options(
                joinedload(Reminder.tenant),
                joinedload(Reminder.payment)
                .joinedload(Payment.lease)
                .joinedload(Lease.property),
            )
            .where(Reminder.id == reminder_id)
        )
        return self.db.scalar(stmt)

    def exists_for_payment_and_stage(self, payment_id: int, stage: str) -> bool:
        stmt = select(func.count()).select_from(Reminder).where(
            Reminder.payment_id == payment_id,
            Reminder.stage == stage,
        )
        return (self.db.scalar(stmt) or 0) > 0

    def list_reminders(
        self,
        status: Optional[str] = None,
        tenant_id: Optional[int] = None,
        stage: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
        owner_id: Optional[int] = None,
    ) -> Tuple[List[Reminder], int]:
        stmt = (
            select(Reminder)
            .join(Reminder.payment)
            .join(Payment.lease)
            .join(Lease.property)
            .options(
                joinedload(Reminder.tenant),
                joinedload(Reminder.payment)
                .joinedload(Payment.lease)
                .joinedload(Lease.property),
            )
        )
        count_stmt = (
            select(func.count())
            .select_from(Reminder)
            .join(Reminder.payment)
            .join(Payment.lease)
            .join(Lease.property)
        )

        filters = []
        if owner_id is not None:
            filters.append(Property.owner_id == owner_id)
        if status:
            filters.append(Reminder.status == status)
        if tenant_id:
            filters.append(Reminder.tenant_id == tenant_id)
        if stage:
            filters.append(Reminder.stage == stage)

        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)

        total = self.db.scalar(count_stmt) or 0
        offset = (page - 1) * page_size
        items = list(
            self.db.scalars(
                stmt.order_by(desc(Reminder.created_at), desc(Reminder.id))
                .offset(offset)
                .limit(page_size)
            ).all()
        )
        return items, total

    def create(self, reminder: Reminder) -> Reminder:
        self.db.add(reminder)
        self.db.commit()
        self.db.refresh(reminder)
        return self.get_by_id(reminder.id)  # type: ignore[return-value]

    def update(self, reminder: Reminder) -> Reminder:
        self.db.add(reminder)
        self.db.commit()
        self.db.refresh(reminder)
        return self.get_by_id(reminder.id)  # type: ignore[return-value]
