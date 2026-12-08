from __future__ import annotations

from typing import List, Optional, Tuple

from sqlalchemy import asc, desc, func, or_, select
from sqlalchemy.orm import Session

from app.models.property import Property


class PropertyRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, property_id: int) -> Optional[Property]:
        return self.db.get(Property, property_id)

    def list_properties(
        self,
        search: Optional[str] = None,
        status: Optional[str] = None,
        city: Optional[str] = None,
        property_type: Optional[str] = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
        page: int = 1,
        page_size: int = 10,
        owner_id: Optional[int] = None,
    ) -> Tuple[List[Property], int]:
        stmt = select(Property)
        count_stmt = select(func.count()).select_from(Property)

        filters = []
        if owner_id is not None:
            filters.append(Property.owner_id == owner_id)
        if search:
            like = f"%{search.strip()}%"
            filters.append(
                or_(
                    Property.title.ilike(like),
                    Property.address.ilike(like),
                    Property.city.ilike(like),
                    Property.description.ilike(like),
                )
            )
        if status:
            filters.append(Property.status == status)
        if city:
            filters.append(Property.city.ilike(city.strip()))
        if property_type:
            filters.append(Property.property_type == property_type)

        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)

        total = self.db.scalar(count_stmt) or 0

        allowed_sorts = {
            "created_at": Property.created_at,
            "monthly_rent": Property.monthly_rent,
            "title": Property.title,
            "city": Property.city,
            "status": Property.status,
        }
        sort_col = allowed_sorts.get(sort_by, Property.created_at)
        order_fn = asc if sort_order.lower() == "asc" else desc
        stmt = stmt.order_by(order_fn(sort_col), desc(Property.id))

        offset = (page - 1) * page_size
        items = list(self.db.scalars(stmt.offset(offset).limit(page_size)).all())
        return items, total

    def create(self, prop: Property) -> Property:
        self.db.add(prop)
        self.db.commit()
        self.db.refresh(prop)
        return prop

    def update(self, prop: Property) -> Property:
        self.db.add(prop)
        self.db.commit()
        self.db.refresh(prop)
        return prop

    def delete(self, prop: Property) -> None:
        self.db.delete(prop)
        self.db.commit()
