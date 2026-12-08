from __future__ import annotations

import math
from typing import Optional

from fastapi import status
from sqlalchemy.orm import Session

from app.core.exceptions import AppException
from app.models.lease import Lease
from app.repositories.lease_repo import LeaseRepository
from app.repositories.property_repo import PropertyRepository
from app.repositories.tenant_repo import TenantRepository
from app.schemas.common import PaginatedResponse
from app.schemas.lease import LeaseCreate, LeaseOut, LeaseUpdate


class LeaseService:
    def __init__(self, db: Session) -> None:
        self.repo = LeaseRepository(db)
        self.property_repo = PropertyRepository(db)
        self.tenant_repo = TenantRepository(db)

    @staticmethod
    def _to_lease_out(lease: Lease) -> LeaseOut:
        return LeaseOut(
            id=lease.id,
            property_id=lease.property_id,
            tenant_id=lease.tenant_id,
            start_date=lease.start_date,
            end_date=lease.end_date,
            monthly_rent=lease.monthly_rent,
            due_day_of_month=lease.due_day_of_month,
            deposit_paid=lease.deposit_paid,
            status=lease.status,
            created_at=lease.created_at,
            property_title=lease.property.title if lease.property else None,
            tenant_name=lease.tenant.full_name if lease.tenant else None,
            tenant_email=lease.tenant.email if lease.tenant else None,
        )

    def list_leases(
        self,
        status_filter: Optional[str] = None,
        property_id: Optional[int] = None,
        tenant_id: Optional[int] = None,
        page: int = 1,
        page_size: int = 20,
        owner_id: Optional[int] = None,
    ) -> PaginatedResponse[LeaseOut]:
        items, total = self.repo.list_leases(
            status=status_filter,
            property_id=property_id,
            tenant_id=tenant_id,
            page=page,
            page_size=page_size,
            owner_id=owner_id,
        )
        total_pages = max(1, math.ceil(total / page_size))
        return PaginatedResponse[LeaseOut](
            items=[self._to_lease_out(item) for item in items],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    def get_lease(self, lease_id: int) -> LeaseOut:
        lease = self.repo.get_by_id(lease_id)
        if not lease:
            raise AppException(
                status_code=status.HTTP_404_NOT_FOUND,
                code="LEASE_NOT_FOUND",
                message=f"Lease {lease_id} not found.",
            )
        return self._to_lease_out(lease)

    def create_lease(self, payload: LeaseCreate, owner_id: Optional[int] = None) -> LeaseOut:
        prop = self.property_repo.get_by_id(payload.property_id)
        if not prop or (owner_id is not None and prop.owner_id != owner_id):
            raise AppException(
                status_code=status.HTTP_404_NOT_FOUND,
                code="PROPERTY_NOT_FOUND",
                message=f"Property {payload.property_id} not found.",
            )
        tenant = self.tenant_repo.get_by_id(payload.tenant_id)
        if not tenant or (owner_id is not None and tenant.owner_id != owner_id):
            raise AppException(
                status_code=status.HTTP_404_NOT_FOUND,
                code="TENANT_NOT_FOUND",
                message=f"Tenant {payload.tenant_id} not found.",
            )

        existing_active = self.repo.get_active_by_property(payload.property_id)
        if existing_active:
            raise AppException(
                status_code=status.HTTP_409_CONFLICT,
                code="ACTIVE_LEASE_CONFLICT",
                message=f"Property '{prop.title}' already has an active lease (Lease #{existing_active.id}).",
            )

        lease = Lease(
            property_id=payload.property_id,
            tenant_id=payload.tenant_id,
            start_date=payload.start_date,
            end_date=payload.end_date,
            monthly_rent=payload.monthly_rent,
            due_day_of_month=payload.due_day_of_month,
            deposit_paid=payload.deposit_paid,
            status="ACTIVE",
        )
        created = self.repo.create(lease)

        prop.status = "OCCUPIED"
        self.property_repo.update(prop)

        return self._to_lease_out(created)

    def update_lease(self, lease_id: int, payload: LeaseUpdate) -> LeaseOut:
        lease = self.repo.get_by_id(lease_id)
        if not lease:
            raise AppException(
                status_code=status.HTTP_404_NOT_FOUND,
                code="LEASE_NOT_FOUND",
                message=f"Lease {lease_id} not found.",
            )

        update_data = payload.model_dump(exclude_unset=True)
        if "end_date" in update_data and update_data["end_date"] <= lease.start_date:
            raise AppException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                code="INVALID_LEASE_DATES",
                message="end_date must be after start_date.",
            )
        for key, value in update_data.items():
            setattr(lease, key, value)
        updated = self.repo.update(lease)
        return self._to_lease_out(updated)

    def end_lease(self, lease_id: int, terminated: bool = False) -> LeaseOut:
        lease = self.repo.get_by_id(lease_id)
        if not lease:
            raise AppException(
                status_code=status.HTTP_404_NOT_FOUND,
                code="LEASE_NOT_FOUND",
                message=f"Lease {lease_id} not found.",
            )
        if lease.status != "ACTIVE":
            raise AppException(
                status_code=status.HTTP_409_CONFLICT,
                code="LEASE_NOT_ACTIVE",
                message=f"Lease {lease_id} is already {lease.status}.",
            )

        lease.status = "TERMINATED" if terminated else "ENDED"
        updated = self.repo.update(lease)

        prop = self.property_repo.get_by_id(lease.property_id)
        if prop:
            prop.status = "AVAILABLE"
            self.property_repo.update(prop)

        return self._to_lease_out(updated)
