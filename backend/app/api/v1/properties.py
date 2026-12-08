from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import MessageResponse, PaginatedResponse
from app.schemas.property import PropertyCreate, PropertyDetailOut, PropertyOut, PropertyUpdate
from app.services.property_service import PropertyService

router = APIRouter(prefix="/properties", tags=["Properties"])


@router.get(
    "",
    response_model=PaginatedResponse[PropertyOut],
    summary="List properties",
    description="Search, filter, sort, and paginate rental properties.",
)
def list_properties(
    search: Optional[str] = Query(default=None, description="Search title, address, city, or description"),
    status_filter: Optional[str] = Query(default=None, alias="status", description="AVAILABLE, OCCUPIED, or MAINTENANCE"),
    city: Optional[str] = Query(default=None),
    property_type: Optional[str] = Query(default=None, description="apartment, house, commercial, or studio"),
    sort_by: str = Query(default="created_at"),
    sort_order: str = Query(default="desc"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> PaginatedResponse[PropertyOut]:
    return PropertyService(db).list_properties(
        search=search,
        status_filter=status_filter,
        city=city,
        property_type=property_type,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        page_size=page_size,
        owner_id=admin.id,
    )


@router.post(
    "",
    response_model=PropertyOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create property",
)
def create_property(
    payload: PropertyCreate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> PropertyOut:
    return PropertyService(db).create_property(payload, owner_id=admin.id)


@router.get(
    "/{property_id}",
    response_model=PropertyDetailOut,
    summary="Get property details",
    description="Returns property information along with its active lease and payment history.",
)
def get_property(
    property_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> PropertyDetailOut:
    return PropertyService(db).get_property_detail(property_id, owner_id=admin.id)


@router.put(
    "/{property_id}",
    response_model=PropertyOut,
    summary="Update property",
)
def update_property(
    property_id: int,
    payload: PropertyUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> PropertyOut:
    return PropertyService(db).update_property(property_id, payload, owner_id=admin.id)


@router.delete(
    "/{property_id}",
    response_model=MessageResponse,
    summary="Delete property",
)
def delete_property(
    property_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> MessageResponse:
    PropertyService(db).delete_property(property_id, owner_id=admin.id)
    return MessageResponse(message="Property deleted successfully.")
