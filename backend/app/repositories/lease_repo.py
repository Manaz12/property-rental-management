from __future__ import annotations

from typing import List, Optional, Tuple

from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session, joinedload

from app.models.lease import Lease
from app.models.property import Property


class LeaseRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, lease_id: int) -> Optional[Lease]:
        stmt = (
            select(Lease)
            .options(joinedload(Lease.property), joinedload(Lease.tenant))
            .where(Lease.id == lease_id)
        )
        return self.db.scalar(stmt)

    def get_active_by_property(self, property_id: int) -> Optional[Lease]:
        stmt = (
            select(Lease)
            .options(joinedload(Lease.tenant), joinedload(Lease.property))
            .where(Lease.property_id == property_id, Lease.status == "ACTIVE")
        )
        return self.db.scalar(stmt)

    def list_active_leases(self, owner_id: Optional[int] = None) -> List[Lease]:
        stmt = (
            select(Lease)
            .join(Lease.property)
            .options(joinedload(Lease.property), joinedload(Lease.tenant))
            .where(Lease.status == "ACTIVE")
        )
        if owner_id is not None:
            stmt = stmt.where(Property.owner_id == owner_id)
        return list(self.db.scalars(stmt).all())

    def list_leases(
        self,
        status: Optional[str] = None,
        property_id: Optional[int] = None,
        tenant_id: Optional[int] = None,
        page: int = 1,
        page_size: int = 20,
        owner_id: Optional[int] = None,
    ) -> Tuple[List[Lease], int]:
        stmt = select(Lease).join(Lease.property).options(joinedload(Lease.property), joinedload(Lease.tenant))
        count_stmt = select(func.count()).select_from(Lease).join(Lease.property)

        filters = []
        if owner_id is not None:
            filters.append(Property.owner_id == owner_id)
        if status:
            filters.append(Lease.status == status)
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
                stmt.order_by(desc(Lease.created_at), desc(Lease.id))
                .offset(offset)
                .limit(page_size)
            ).all()
        )
        return items, total

    def create(self, lease: Lease) -> Lease:
        self.db.add(lease)
        self.db.commit()
        self.db.refresh(lease)
        return self.get_by_id(lease.id)  # type: ignore[return-value]

    def update(self, lease: Lease) -> Lease:
        self.db.add(lease)
        self.db.commit()
        self.db.refresh(lease)
        return self.get_by_id(lease.id)  # type: ignore[return-value]

    def delete(self, lease: Lease) -> None:
        self.db.delete(lease)
        self.db.commit()
