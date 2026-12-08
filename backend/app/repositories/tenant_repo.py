from __future__ import annotations

from typing import List, Optional, Tuple

from sqlalchemy import desc, func, or_, select
from sqlalchemy.orm import Session

from app.models.tenant import Tenant


class TenantRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, tenant_id: int) -> Optional[Tenant]:
        return self.db.get(Tenant, tenant_id)

    def get_by_email(self, email: str) -> Optional[Tenant]:
        stmt = select(Tenant).where(Tenant.email == email.lower())
        return self.db.scalar(stmt)

    def get_by_user_id(self, user_id: int) -> Optional[Tenant]:
        stmt = select(Tenant).where(Tenant.user_id == user_id)
        return self.db.scalar(stmt)

    def list_tenants(
        self,
        search: Optional[str] = None,
        page: int = 1,
        page_size: int = 10,
        owner_id: Optional[int] = None,
    ) -> Tuple[List[Tenant], int]:
        stmt = select(Tenant)
        count_stmt = select(func.count()).select_from(Tenant)

        filters = []
        if owner_id is not None:
            filters.append(Tenant.owner_id == owner_id)
        if search:
            like = f"%{search.strip()}%"
            filters.append(
                or_(
                    Tenant.full_name.ilike(like),
                    Tenant.email.ilike(like),
                    Tenant.phone.ilike(like),
                    Tenant.id_proof_number.ilike(like),
                )
            )
        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)

        total = self.db.scalar(count_stmt) or 0
        offset = (page - 1) * page_size
        items = list(
            self.db.scalars(
                stmt.order_by(desc(Tenant.created_at), desc(Tenant.id))
                .offset(offset)
                .limit(page_size)
            ).all()
        )
        return items, total

    def create(self, tenant: Tenant) -> Tenant:
        self.db.add(tenant)
        self.db.commit()
        self.db.refresh(tenant)
        return tenant

    def update(self, tenant: Tenant) -> Tenant:
        self.db.add(tenant)
        self.db.commit()
        self.db.refresh(tenant)
        return tenant

    def delete(self, tenant: Tenant) -> None:
        self.db.delete(tenant)
        self.db.commit()
