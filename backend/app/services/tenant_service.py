from __future__ import annotations

import math
from typing import Optional

from fastapi import status
from sqlalchemy.orm import Session

from app.core.exceptions import AppException
from app.models.tenant import Tenant
from app.repositories.tenant_repo import TenantRepository
from app.repositories.user_repo import UserRepository
from app.schemas.common import PaginatedResponse
from app.schemas.tenant import TenantCreate, TenantOut, TenantUpdate


class TenantService:
    def __init__(self, db: Session) -> None:
        self.repo = TenantRepository(db)
        self.user_repo = UserRepository(db)

    def list_tenants(
        self,
        search: Optional[str] = None,
        page: int = 1,
        page_size: int = 10,
    ) -> PaginatedResponse[TenantOut]:
        items, total = self.repo.list_tenants(search=search, page=page, page_size=page_size)
        total_pages = max(1, math.ceil(total / page_size))
        return PaginatedResponse[TenantOut](
            items=[TenantOut.model_validate(item) for item in items],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    def get_tenant(self, tenant_id: int) -> TenantOut:
        tenant = self.repo.get_by_id(tenant_id)
        if not tenant:
            raise AppException(
                status_code=status.HTTP_404_NOT_FOUND,
                code="TENANT_NOT_FOUND",
                message=f"Tenant {tenant_id} not found.",
            )
        return TenantOut.model_validate(tenant)

    def create_tenant(self, payload: TenantCreate) -> TenantOut:
        existing = self.repo.get_by_email(payload.email)
        if existing:
            raise AppException(
                status_code=status.HTTP_409_CONFLICT,
                code="TENANT_EMAIL_EXISTS",
                message="A tenant with this email already exists.",
            )

        data = payload.model_dump()
        data["email"] = payload.email.lower()
        if data.get("user_id") is None:
            user = self.user_repo.get_by_email(data["email"])
            if user and not self.repo.get_by_user_id(user.id):
                data["user_id"] = user.id

        tenant = Tenant(**data)
        created = self.repo.create(tenant)
        return TenantOut.model_validate(created)

    def update_tenant(self, tenant_id: int, payload: TenantUpdate) -> TenantOut:
        tenant = self.repo.get_by_id(tenant_id)
        if not tenant:
            raise AppException(
                status_code=status.HTTP_404_NOT_FOUND,
                code="TENANT_NOT_FOUND",
                message=f"Tenant {tenant_id} not found.",
            )

        update_data = payload.model_dump(exclude_unset=True)
        if "email" in update_data and update_data["email"]:
            new_email = update_data["email"].lower()
            other = self.repo.get_by_email(new_email)
            if other and other.id != tenant_id:
                raise AppException(
                    status_code=status.HTTP_409_CONFLICT,
                    code="TENANT_EMAIL_EXISTS",
                    message="Another tenant with this email already exists.",
                )
            update_data["email"] = new_email

        for key, value in update_data.items():
            setattr(tenant, key, value)
        updated = self.repo.update(tenant)
        return TenantOut.model_validate(updated)

    def delete_tenant(self, tenant_id: int) -> None:
        tenant = self.repo.get_by_id(tenant_id)
        if not tenant:
            raise AppException(
                status_code=status.HTTP_404_NOT_FOUND,
                code="TENANT_NOT_FOUND",
                message=f"Tenant {tenant_id} not found.",
            )
        has_active = any(l.status == "ACTIVE" for l in tenant.leases)
        if has_active:
            raise AppException(
                status_code=status.HTTP_409_CONFLICT,
                code="TENANT_HAS_ACTIVE_LEASE",
                message="Cannot delete a tenant with an active lease. End the lease first.",
            )
        self.repo.delete(tenant)
