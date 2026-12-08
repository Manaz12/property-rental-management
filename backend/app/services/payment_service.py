from __future__ import annotations

import calendar
import csv
import math
from datetime import date
from io import StringIO
from typing import Optional

from fastapi import status
from sqlalchemy.orm import Session

from app.core.exceptions import AppException
from app.models.payment import Payment
from app.repositories.lease_repo import LeaseRepository
from app.repositories.payment_repo import PaymentRepository
from app.schemas.common import PaginatedResponse
from app.schemas.payment import (
    GenerateDuesResponse,
    PaymentCreate,
    PaymentOut,
    PaymentRecordRequest,
    PaymentUpdate,
)
from app.services.pdf_service import build_payment_receipt_pdf


class PaymentService:
    def __init__(self, db: Session) -> None:
        self.repo = PaymentRepository(db)
        self.lease_repo = LeaseRepository(db)

    @staticmethod
    def _to_payment_out(payment: Payment) -> PaymentOut:
        lease = payment.lease
        return PaymentOut(
            id=payment.id,
            lease_id=payment.lease_id,
            amount_due=payment.amount_due,
            amount_paid=payment.amount_paid,
            due_date=payment.due_date,
            paid_date=payment.paid_date,
            method=payment.method,
            reference_no=payment.reference_no,
            status=payment.status,
            notes=payment.notes,
            created_at=payment.created_at,
            property_id=lease.property_id if lease else None,
            property_title=lease.property.title if lease and lease.property else None,
            tenant_id=lease.tenant_id if lease else None,
            tenant_name=lease.tenant.full_name if lease and lease.tenant else None,
        )

    def list_payments(
        self,
        status_filter: Optional[str] = None,
        month: Optional[str] = None,
        property_id: Optional[int] = None,
        tenant_id: Optional[int] = None,
        page: int = 1,
        page_size: int = 20,
        owner_id: Optional[int] = None,
    ) -> PaginatedResponse[PaymentOut]:
        items, total = self.repo.list_payments(
            status=status_filter,
            month=month,
            property_id=property_id,
            tenant_id=tenant_id,
            page=page,
            page_size=page_size,
            owner_id=owner_id,
        )
        total_pages = max(1, math.ceil(total / page_size))
        return PaginatedResponse[PaymentOut](
            items=[self._to_payment_out(p) for p in items],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    def get_payment(self, payment_id: int) -> Payment:
        payment = self.repo.get_by_id(payment_id)
        if not payment:
            raise AppException(
                status_code=status.HTTP_404_NOT_FOUND,
                code="PAYMENT_NOT_FOUND",
                message=f"Payment {payment_id} not found.",
            )
        return payment

    def get_payment_out(self, payment_id: int) -> PaymentOut:
        return self._to_payment_out(self.get_payment(payment_id))

    def create_payment(self, payload: PaymentCreate) -> PaymentOut:
        lease = self.lease_repo.get_by_id(payload.lease_id)
        if not lease:
            raise AppException(
                status_code=status.HTTP_404_NOT_FOUND,
                code="LEASE_NOT_FOUND",
                message=f"Lease {payload.lease_id} not found.",
            )
        initial_status = "OVERDUE" if payload.due_date < date.today() else "PENDING"
        payment = Payment(
            lease_id=payload.lease_id,
            amount_due=payload.amount_due,
            amount_paid=0.0,
            due_date=payload.due_date,
            status=initial_status,
            notes=payload.notes,
        )
        created = self.repo.create(payment)
        return self._to_payment_out(created)

    def update_payment(self, payment_id: int, payload: PaymentUpdate) -> PaymentOut:
        payment = self.get_payment(payment_id)
        if payment.status == "VOID":
            raise AppException(
                status_code=status.HTTP_409_CONFLICT,
                code="PAYMENT_VOID",
                message="Cannot edit a voided payment.",
            )
        update_data = payload.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(payment, key, value)

        if payment.amount_paid >= payment.amount_due:
            payment.status = "PAID"
        elif payment.amount_paid > 0:
            payment.status = "PARTIAL"
        elif payment.due_date < date.today():
            payment.status = "OVERDUE"
        else:
            payment.status = "PENDING"

        updated = self.repo.update(payment)
        return self._to_payment_out(updated)

    def record_payment(self, payment_id: int, payload: PaymentRecordRequest) -> PaymentOut:
        payment = self.get_payment(payment_id)
        if payment.status == "VOID":
            raise AppException(
                status_code=status.HTTP_409_CONFLICT,
                code="PAYMENT_VOID",
                message="Cannot record payment on a voided invoice.",
            )
        if payment.status == "PAID":
            raise AppException(
                status_code=status.HTTP_409_CONFLICT,
                code="PAYMENT_ALREADY_PAID",
                message="This payment is already fully paid.",
            )

        payment.amount_paid = round(payment.amount_paid + payload.amount_paid, 2)
        payment.paid_date = payload.paid_date or date.today()
        payment.method = payload.method
        if payload.reference_no:
            payment.reference_no = payload.reference_no
        if payload.notes:
            payment.notes = payload.notes

        if payment.amount_paid >= payment.amount_due:
            payment.status = "PAID"
        else:
            payment.status = "PARTIAL"

        updated = self.repo.update(payment)
        return self._to_payment_out(updated)

    def void_payment(self, payment_id: int) -> PaymentOut:
        payment = self.get_payment(payment_id)
        payment.status = "VOID"
        updated = self.repo.update(payment)
        return self._to_payment_out(updated)

    def refresh_overdue_statuses(self, today: Optional[date] = None, owner_id: Optional[int] = None) -> int:
        ref_date = today or date.today()
        candidates = self.repo.list_overdue_candidates(ref_date, owner_id=owner_id)
        updated_count = 0
        for payment in candidates:
            payment.status = "OVERDUE"
            self.repo.update(payment)
            updated_count += 1
        return updated_count

    def generate_monthly_dues(
        self, year: Optional[int] = None, month: Optional[int] = None, owner_id: Optional[int] = None
    ) -> GenerateDuesResponse:
        today = date.today()
        target_year = year or today.year
        target_month = month or today.month
        _, last_day = calendar.monthrange(target_year, target_month)

        active_leases = self.lease_repo.list_active_leases(owner_id=owner_id)
        created_count = 0

        for lease in active_leases:
            due_day = min(lease.due_day_of_month, last_day)
            due_date = date(target_year, target_month, due_day)
            if due_date < lease.start_date or due_date > lease.end_date:
                continue

            existing = self.repo.get_by_lease_and_month(lease.id, target_year, target_month)
            if existing:
                continue

            initial_status = "OVERDUE" if due_date < today else "PENDING"
            payment = Payment(
                lease_id=lease.id,
                amount_due=lease.monthly_rent,
                amount_paid=0.0,
                due_date=due_date,
                status=initial_status,
                notes=f"Monthly rent for {target_year:04d}-{target_month:02d}",
            )
            self.repo.create(payment)
            created_count += 1

        overdue_updated = self.refresh_overdue_statuses(today, owner_id=owner_id)
        return GenerateDuesResponse(
            created_count=created_count,
            overdue_updated_count=overdue_updated,
            billing_month=f"{target_year:04d}-{target_month:02d}",
        )

    def get_receipt_pdf(self, payment_id: int) -> bytes:
        payment = self.get_payment(payment_id)
        return build_payment_receipt_pdf(payment)

    def export_csv(
        self,
        status_filter: Optional[str] = None,
        month: Optional[str] = None,
        property_id: Optional[int] = None,
        tenant_id: Optional[int] = None,
        owner_id: Optional[int] = None,
    ) -> str:
        items, _ = self.repo.list_payments(
            status=status_filter,
            month=month,
            property_id=property_id,
            tenant_id=tenant_id,
            page=1,
            page_size=5000,
            owner_id=owner_id,
        )
        output = StringIO()
        writer = csv.writer(output)
        writer.writerow(
            [
                "Payment ID",
                "Lease ID",
                "Property",
                "Tenant",
                "Due Date",
                "Paid Date",
                "Amount Due",
                "Amount Paid",
                "Status",
                "Method",
                "Reference No",
            ]
        )
        for p in items:
            out = self._to_payment_out(p)
            writer.writerow(
                [
                    out.id,
                    out.lease_id,
                    out.property_title or "",
                    out.tenant_name or "",
                    out.due_date.isoformat(),
                    out.paid_date.isoformat() if out.paid_date else "",
                    f"{out.amount_due:.2f}",
                    f"{out.amount_paid:.2f}",
                    out.status,
                    out.method or "",
                    out.reference_no or "",
                ]
            )
        return output.getvalue()
