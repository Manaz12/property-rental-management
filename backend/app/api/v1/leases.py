from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_optional_tenant_id, require_admin, resolve_tenant_scope
from app.core.exceptions import AppException
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.lease import LeaseCreate, LeaseOut, LeaseUpdate
from app.services.lease_service import LeaseService

router = APIRouter(prefix="/leases", tags=["Leases"])


@router.get(
    "",
    response_model=PaginatedResponse[LeaseOut],
    summary="List leases",
    description="Admins see all leases; tenants see only their own leases.",
)
def list_leases(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    property_id: Optional[int] = Query(default=None),
    tenant_id: Optional[int] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[LeaseOut]:
    is_tenant, scoped_tenant_id = get_optional_tenant_id(current_user, db)
    if is_tenant and scoped_tenant_id is None:
        return PaginatedResponse(items=[], total=0, page=page, page_size=page_size, total_pages=1)
    effective_tenant_id = scoped_tenant_id if is_tenant else tenant_id
    return LeaseService(db).list_leases(
        status_filter=status_filter,
        property_id=property_id,
        tenant_id=effective_tenant_id,
        page=page,
        page_size=page_size,
        owner_id=None if is_tenant else current_user.id,
    )


@router.post(
    "",
    response_model=LeaseOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create lease",
    description="Creates an ACTIVE lease, prevents duplicate active leases on a property, and marks the property OCCUPIED.",
)
def create_lease(
    payload: LeaseCreate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> LeaseOut:
    return LeaseService(db).create_lease(payload, owner_id=admin.id)


@router.get(
    "/{lease_id}",
    response_model=LeaseOut,
    summary="Get lease by ID",
)
def get_lease(
    lease_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LeaseOut:
    lease = LeaseService(db).get_lease(lease_id)
    scoped_tenant_id = resolve_tenant_scope(current_user, db)
    if scoped_tenant_id is not None and lease.tenant_id != scoped_tenant_id:
        raise AppException(
            status_code=status.HTTP_403_FORBIDDEN,
            code="FORBIDDEN",
            message="You do not have permission to view this lease.",
        )
    return lease


@router.put(
    "/{lease_id}",
    response_model=LeaseOut,
    summary="Update lease",
)
def update_lease(
    lease_id: int,
    payload: LeaseUpdate,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> LeaseOut:
    return LeaseService(db).update_lease(lease_id, payload)


@router.post(
    "/{lease_id}/end",
    response_model=LeaseOut,
    summary="End or terminate lease",
    description="Ends an ACTIVE lease and sets the property status back to AVAILABLE.",
)
def end_lease(
    lease_id: int,
    terminated: bool = Query(default=False),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> LeaseOut:
    return LeaseService(db).end_lease(lease_id, terminated=terminated)
