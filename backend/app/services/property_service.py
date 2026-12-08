from __future__ import annotations

import math
from typing import Optional

from fastapi import status
from sqlalchemy.orm import Session

from app.core.exceptions import AppException
from app.models.property import Property
from app.repositories.lease_repo import LeaseRepository
from app.repositories.payment_repo import PaymentRepository
from app.repositories.property_repo import PropertyRepository
from app.schemas.common import PaginatedResponse
from app.schemas.property import (
    PropertyCreate,
    PropertyDetailOut,
    PropertyLeaseSummary,
    PropertyOut,
    PropertyPaymentSummary,
    PropertyUpdate,
)


class PropertyService:
    def __init__(self, db: Session) -> None:
        self.repo = PropertyRepository(db)
        self.lease_repo = LeaseRepository(db)
        self.payment_repo = PaymentRepository(db)

    def list_properties(
        self,
        search: Optional[str] = None,
        status_filter: Optional[str] = None,
        city: Optional[str] = None,
        property_type: Optional[str] = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
        page: int = 1,
        page_size: int = 10,
        owner_id: Optional[int] = None,
    ) -> PaginatedResponse[PropertyOut]:
        items, total = self.repo.list_properties(
            search=search,
            status=status_filter,
            city=city,
            property_type=property_type,
            sort_by=sort_by,
            sort_order=sort_order,
            page=page,
            page_size=page_size,
            owner_id=owner_id,
        )
        total_pages = max(1, math.ceil(total / page_size))
        return PaginatedResponse[PropertyOut](
            items=[PropertyOut.model_validate(item) for item in items],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    def get_property_detail(self, property_id: int, owner_id: Optional[int] = None) -> PropertyDetailOut:
        prop = self.repo.get_by_id(property_id)
        if not prop or (owner_id is not None and prop.owner_id != owner_id):
            raise AppException(
                status_code=status.HTTP_404_NOT_FOUND,
                code="PROPERTY_NOT_FOUND",
                message=f"Property {property_id} not found.",
            )

        active_lease = self.lease_repo.get_active_by_property(property_id)
        active_lease_summary: Optional[PropertyLeaseSummary] = None
        if active_lease:
            active_lease_summary = PropertyLeaseSummary(
                id=active_lease.id,
                tenant_id=active_lease.tenant_id,
                tenant_name=active_lease.tenant.full_name,
                tenant_email=active_lease.tenant.email,
                start_date=active_lease.start_date,
                end_date=active_lease.end_date,
                monthly_rent=active_lease.monthly_rent,
                due_day_of_month=active_lease.due_day_of_month,
                status=active_lease.status,
            )

        payments, _ = self.payment_repo.list_payments(property_id=property_id, page=1, page_size=50)
        payment_history = [
            PropertyPaymentSummary(
                id=p.id,
                lease_id=p.lease_id,
                amount_due=p.amount_due,
                amount_paid=p.amount_paid,
                due_date=p.due_date,
                paid_date=p.paid_date,
                status=p.status,
                method=p.method,
            )
            for p in payments
        ]

        base = PropertyOut.model_validate(prop)
        return PropertyDetailOut(
            **base.model_dump(),
            active_lease=active_lease_summary,
            payment_history=payment_history,
        )

    def create_property(self, payload: PropertyCreate, owner_id: Optional[int] = None) -> PropertyOut:
        prop = Property(**payload.model_dump(), owner_id=owner_id)
        created = self.repo.create(prop)
        return PropertyOut.model_validate(created)

    def update_property(self, property_id: int, payload: PropertyUpdate, owner_id: Optional[int] = None) -> PropertyOut:
        prop = self.repo.get_by_id(property_id)
        if not prop or (owner_id is not None and prop.owner_id != owner_id):
            raise AppException(
                status_code=status.HTTP_404_NOT_FOUND,
                code="PROPERTY_NOT_FOUND",
                message=f"Property {property_id} not found.",
            )

        update_data = payload.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(prop, key, value)
        updated = self.repo.update(prop)
        return PropertyOut.model_validate(updated)

    def delete_property(self, property_id: int, owner_id: Optional[int] = None) -> None:
        prop = self.repo.get_by_id(property_id)
        if not prop or (owner_id is not None and prop.owner_id != owner_id):
            raise AppException(
                status_code=status.HTTP_404_NOT_FOUND,
                code="PROPERTY_NOT_FOUND",
                message=f"Property {property_id} not found.",
            )
        active_lease = self.lease_repo.get_active_by_property(property_id)
        if active_lease:
            raise AppException(
                status_code=status.HTTP_409_CONFLICT,
                code="PROPERTY_HAS_ACTIVE_LEASE",
                message="Cannot delete a property with an active lease. End the lease first.",
            )
        self.repo.delete(prop)
