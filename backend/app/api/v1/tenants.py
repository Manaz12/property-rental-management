from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import MessageResponse, PaginatedResponse
from app.schemas.tenant import TenantCreate, TenantOut, TenantUpdate
from app.services.tenant_service import TenantService

router = APIRouter(prefix="/tenants", tags=["Tenants"])


@router.get(
    "",
    response_model=PaginatedResponse[TenantOut],
    summary="List tenants",
)
def list_tenants(
    search: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> PaginatedResponse[TenantOut]:
    return TenantService(db).list_tenants(
        search=search, page=page, page_size=page_size, owner_id=admin.id
    )


@router.post(
    "",
    response_model=TenantOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create tenant",
)
def create_tenant(
    payload: TenantCreate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> TenantOut:
    return TenantService(db).create_tenant(payload, owner_id=admin.id)


@router.get(
    "/{tenant_id}",
    response_model=TenantOut,
    summary="Get tenant by ID",
)
def get_tenant(
    tenant_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> TenantOut:
    return TenantService(db).get_tenant(tenant_id, owner_id=admin.id)


@router.put(
    "/{tenant_id}",
    response_model=TenantOut,
    summary="Update tenant",
)
def update_tenant(
    tenant_id: int,
    payload: TenantUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> TenantOut:
    return TenantService(db).update_tenant(tenant_id, payload, owner_id=admin.id)


@router.delete(
    "/{tenant_id}",
    response_model=MessageResponse,
    summary="Delete tenant",
)
def delete_tenant(
    tenant_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> MessageResponse:
    TenantService(db).delete_tenant(tenant_id, owner_id=admin.id)
    return MessageResponse(message="Tenant deleted successfully.")
