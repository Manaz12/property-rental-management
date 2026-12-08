from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_optional_tenant_id, require_admin, resolve_tenant_scope
from app.core.exceptions import AppException
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.payment import (
    GenerateDuesResponse,
    PaymentCreate,
    PaymentOut,
    PaymentRecordRequest,
    PaymentUpdate,
)
from app.services.payment_service import PaymentService

router = APIRouter(prefix="/payments", tags=["Payments"])


@router.get(
    "",
    response_model=PaginatedResponse[PaymentOut],
    summary="List payments",
    description="Admins see all payments; tenants see only their own payments.",
)
def list_payments(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    month: Optional[str] = Query(default=None, description="YYYY-MM"),
    property_id: Optional[int] = Query(default=None),
    tenant_id: Optional[int] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[PaymentOut]:
    is_tenant, scoped_tenant_id = get_optional_tenant_id(current_user, db)
    if is_tenant and scoped_tenant_id is None:
        return PaginatedResponse(items=[], total=0, page=page, page_size=page_size, total_pages=1)
    effective_tenant_id = scoped_tenant_id if is_tenant else tenant_id
    return PaymentService(db).list_payments(
        status_filter=status_filter,
        month=month,
        property_id=property_id,
        tenant_id=effective_tenant_id,
        page=page,
        page_size=page_size,
        owner_id=None if is_tenant else current_user.id,
    )


@router.post(
    "",
    response_model=PaymentOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create payment invoice",
)
def create_payment(
    payload: PaymentCreate,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> PaymentOut:
    return PaymentService(db).create_payment(payload)


@router.post(
    "/generate-dues",
    response_model=GenerateDuesResponse,
    summary="Generate monthly rent dues",
    description="Creates PENDING rent invoices for all active leases for the target month and updates overdue statuses.",
)
def generate_dues(
    year: Optional[int] = Query(default=None, ge=2020, le=2100),
    month: Optional[int] = Query(default=None, ge=1, le=12),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> GenerateDuesResponse:
    return PaymentService(db).generate_monthly_dues(year=year, month=month, owner_id=admin.id)


@router.get(
    "/export",
    summary="Export payments as CSV",
)
def export_payments_csv(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    month: Optional[str] = Query(default=None),
    property_id: Optional[int] = Query(default=None),
    tenant_id: Optional[int] = Query(default=None),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> Response:
    csv_data = PaymentService(db).export_csv(
        status_filter=status_filter,
        month=month,
        property_id=property_id,
        tenant_id=tenant_id,
        owner_id=admin.id,
    )
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=payments_export.csv"},
    )


@router.get(
    "/{payment_id}",
    response_model=PaymentOut,
    summary="Get payment by ID",
)
def get_payment(
    payment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaymentOut:
    payment = PaymentService(db).get_payment_out(payment_id)
    scoped_tenant_id = resolve_tenant_scope(current_user, db)
    if scoped_tenant_id is not None and payment.tenant_id != scoped_tenant_id:
        raise AppException(
            status_code=status.HTTP_403_FORBIDDEN,
            code="FORBIDDEN",
            message="You do not have permission to view this payment.",
        )
    return payment


@router.put(
    "/{payment_id}",
    response_model=PaymentOut,
    summary="Update payment",
)
def update_payment(
    payment_id: int,
    payload: PaymentUpdate,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> PaymentOut:
    return PaymentService(db).update_payment(payment_id, payload)


@router.post(
    "/{payment_id}/record",
    response_model=PaymentOut,
    summary="Record full or partial payment",
)
def record_payment(
    payment_id: int,
    payload: PaymentRecordRequest,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> PaymentOut:
    return PaymentService(db).record_payment(payment_id, payload)


@router.post(
    "/{payment_id}/void",
    response_model=PaymentOut,
    summary="Void payment",
)
def void_payment(
    payment_id: int,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> PaymentOut:
    return PaymentService(db).void_payment(payment_id)


@router.get(
    "/{payment_id}/receipt",
    summary="Download PDF payment receipt",
)
def download_receipt(
    payment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    service = PaymentService(db)
    payment = service.get_payment_out(payment_id)
    scoped_tenant_id = resolve_tenant_scope(current_user, db)
    if scoped_tenant_id is not None and payment.tenant_id != scoped_tenant_id:
        raise AppException(
            status_code=status.HTTP_403_FORBIDDEN,
            code="FORBIDDEN",
            message="You do not have permission to download this receipt.",
        )
    pdf_bytes = service.get_receipt_pdf(payment_id)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=receipt_{payment_id}.pdf"},
    )
