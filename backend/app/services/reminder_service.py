from __future__ import annotations

import math
from datetime import date, datetime, timezone
from typing import Optional, Tuple

from fastapi import status
from sqlalchemy.orm import Session

from app.core.exceptions import AppException
from app.models.payment import Payment
from app.models.reminder import Reminder
from app.repositories.payment_repo import PaymentRepository
from app.repositories.reminder_repo import ReminderRepository
from app.schemas.common import PaginatedResponse
from app.schemas.reminder import (
    ReminderOut,
    ReminderPreviewRequest,
    ReminderPreviewResponse,
    ReminderRegenerateRequest,
    ReminderRunResponse,
    ReminderUpdateMessage,
)
from app.services.ai_service import generate_reminder_message
from app.services.email_service import send_email


def determine_stage_and_tone(due_date: date, today: Optional[date] = None) -> Tuple[Optional[str], str]:
    ref = today or date.today()
    days_overdue = (ref - due_date).days
    if days_overdue == -3:
        return "BEFORE_DUE_3D", "friendly"
    if days_overdue == 0:
        return "DUE_TODAY", "neutral"
    if 3 <= days_overdue < 7:
        return "OVERDUE_3D", "firm"
    if days_overdue >= 7:
        return "OVERDUE_7D", "firm"
    return None, "friendly"


def infer_manual_stage_and_tone(due_date: date, today: Optional[date] = None) -> Tuple[str, str]:
    ref = today or date.today()
    days_overdue = (ref - due_date).days
    if days_overdue < 0:
        return "BEFORE_DUE_3D", "friendly"
    if days_overdue == 0:
        return "DUE_TODAY", "neutral"
    if days_overdue < 7:
        return "OVERDUE_3D", "firm"
    return "OVERDUE_7D", "firm"


class ReminderService:
    def __init__(self, db: Session) -> None:
        self.repo = ReminderRepository(db)
        self.payment_repo = PaymentRepository(db)

    @staticmethod
    def _to_reminder_out(reminder: Reminder) -> ReminderOut:
        payment = reminder.payment
        prop = payment.lease.property if payment and payment.lease else None
        remaining = max(0.0, payment.amount_due - payment.amount_paid) if payment else None
        return ReminderOut(
            id=reminder.id,
            payment_id=reminder.payment_id,
            tenant_id=reminder.tenant_id,
            stage=reminder.stage,
            channel=reminder.channel,
            tone=reminder.tone,
            message=reminder.message,
            ai_generated=reminder.ai_generated,
            status=reminder.status,
            sent_at=reminder.sent_at,
            error_message=reminder.error_message,
            created_at=reminder.created_at,
            tenant_name=reminder.tenant.full_name if reminder.tenant else None,
            tenant_email=reminder.tenant.email if reminder.tenant else None,
            property_title=prop.title if prop else None,
            amount_remaining=remaining,
            due_date=payment.due_date if payment else None,
        )

    def _build_history_summary(self, tenant_id: int) -> str:
        payments = self.payment_repo.list_by_tenant(tenant_id)
        if not payments:
            return "No prior payment history."
        paid = sum(1 for p in payments if p.status == "PAID")
        overdue = sum(1 for p in payments if p.status == "OVERDUE")
        return f"{paid} paid on/after due, {overdue} currently overdue out of {len(payments)} total invoices."

    def list_reminders(
        self,
        status_filter: Optional[str] = None,
        tenant_id: Optional[int] = None,
        stage: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
        owner_id: Optional[int] = None,
    ) -> PaginatedResponse[ReminderOut]:
        items, total = self.repo.list_reminders(
            status=status_filter,
            tenant_id=tenant_id,
            stage=stage,
            page=page,
            page_size=page_size,
            owner_id=owner_id,
        )
        total_pages = max(1, math.ceil(total / page_size))
        return PaginatedResponse[ReminderOut](
            items=[self._to_reminder_out(r) for r in items],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    def preview_reminder(self, payload: ReminderPreviewRequest) -> ReminderPreviewResponse:
        payment = self.payment_repo.get_by_id(payload.payment_id)
        if not payment:
            raise AppException(
                status_code=status.HTTP_404_NOT_FOUND,
                code="PAYMENT_NOT_FOUND",
                message=f"Payment {payload.payment_id} not found.",
            )
        if payment.status in ("PAID", "VOID"):
            raise AppException(
                status_code=status.HTTP_409_CONFLICT,
                code="PAYMENT_NOT_DUE",
                message=f"Payment {payload.payment_id} is {payment.status} and does not need a reminder.",
            )

        today = date.today()
        stage, default_tone = infer_manual_stage_and_tone(payment.due_date, today)
        tone = payload.tone or default_tone
        days_overdue = max(0, (today - payment.due_date).days)
        amount_remaining = round(max(0.0, payment.amount_due - payment.amount_paid), 2)

        tenant = payment.lease.tenant
        prop = payment.lease.property
        history_summary = self._build_history_summary(tenant.id)

        message, ai_generated = generate_reminder_message(
            tenant_name=tenant.full_name,
            property_title=prop.title,
            amount_remaining=amount_remaining,
            due_date=payment.due_date,
            days_overdue=days_overdue,
            stage=stage,
            tone=tone,
            payment_history_summary=history_summary,
        )

        return ReminderPreviewResponse(
            payment_id=payment.id,
            tenant_id=tenant.id,
            tenant_name=tenant.full_name,
            property_title=prop.title,
            amount_remaining=amount_remaining,
            due_date=payment.due_date,
            days_overdue=days_overdue,
            stage=stage,  # type: ignore[arg-type]
            tone=tone,  # type: ignore[arg-type]
            channel=payload.channel,
            message=message,
            ai_generated=ai_generated,
        )

    def create_queued_reminder_from_preview(self, payload: ReminderPreviewRequest) -> ReminderOut:
        preview = self.preview_reminder(payload)
        reminder = Reminder(
            payment_id=preview.payment_id,
            tenant_id=preview.tenant_id,
            stage=preview.stage,
            channel=preview.channel,
            tone=preview.tone,
            message=preview.message,
            ai_generated=preview.ai_generated,
            status="QUEUED",
        )
        created = self.repo.create(reminder)
        return self._to_reminder_out(created)

    def update_message(self, reminder_id: int, payload: ReminderUpdateMessage) -> ReminderOut:
        reminder = self.repo.get_by_id(reminder_id)
        if not reminder:
            raise AppException(
                status_code=status.HTTP_404_NOT_FOUND,
                code="REMINDER_NOT_FOUND",
                message=f"Reminder {reminder_id} not found.",
            )
        reminder.message = payload.message
        if payload.tone:
            reminder.tone = payload.tone
        updated = self.repo.update(reminder)
        return self._to_reminder_out(updated)

    def regenerate_reminder(
        self, reminder_id: int, payload: ReminderRegenerateRequest
    ) -> ReminderOut:
        reminder = self.repo.get_by_id(reminder_id)
        if not reminder:
            raise AppException(
                status_code=status.HTTP_404_NOT_FOUND,
                code="REMINDER_NOT_FOUND",
                message=f"Reminder {reminder_id} not found.",
            )
        payment = reminder.payment
        today = date.today()
        days_overdue = max(0, (today - payment.due_date).days)
        amount_remaining = round(max(0.0, payment.amount_due - payment.amount_paid), 2)
        tone = payload.tone or reminder.tone
        history_summary = self._build_history_summary(reminder.tenant_id)

        message, ai_generated = generate_reminder_message(
            tenant_name=reminder.tenant.full_name,
            property_title=payment.lease.property.title,
            amount_remaining=amount_remaining,
            due_date=payment.due_date,
            days_overdue=days_overdue,
            stage=reminder.stage,
            tone=tone,
            payment_history_summary=history_summary,
        )
        reminder.message = message
        reminder.tone = tone
        reminder.ai_generated = ai_generated
        updated = self.repo.update(reminder)
        return self._to_reminder_out(updated)

    def send_reminder(self, reminder_id: int) -> ReminderOut:
        reminder = self.repo.get_by_id(reminder_id)
        if not reminder:
            raise AppException(
                status_code=status.HTTP_404_NOT_FOUND,
                code="REMINDER_NOT_FOUND",
                message=f"Reminder {reminder_id} not found.",
            )

        if reminder.channel == "IN_APP":
            ok, err = True, None
        else:
            subject = f"Rent Reminder - {reminder.payment.lease.property.title}"
            ok, err = send_email(reminder.tenant.email, subject, reminder.message)

        if ok:
            reminder.status = "SENT"
            reminder.sent_at = datetime.now(timezone.utc)
            reminder.error_message = None
        else:
            reminder.status = "FAILED"
            reminder.error_message = err

        updated = self.repo.update(reminder)
        return self._to_reminder_out(updated)

    def run_daily_reminders(
        self,
        today: Optional[date] = None,
        auto_send: bool = True,
        owner_id: Optional[int] = None,
    ) -> ReminderRunResponse:
        ref = today or date.today()
        unpaid_payments = self.payment_repo.list_unpaid_for_reminders(owner_id=owner_id)
        created_count = 0
        sent_count = 0
        skipped_count = 0

        for payment in unpaid_payments:
            stage, default_tone = determine_stage_and_tone(payment.due_date, ref)
            if not stage:
                skipped_count += 1
                continue

            if self.repo.exists_for_payment_and_stage(payment.id, stage):
                skipped_count += 1
                continue

            days_overdue = max(0, (ref - payment.due_date).days)
            amount_remaining = round(max(0.0, payment.amount_due - payment.amount_paid), 2)
            tenant = payment.lease.tenant
            prop = payment.lease.property
            history_summary = self._build_history_summary(tenant.id)

            message, ai_generated = generate_reminder_message(
                tenant_name=tenant.full_name,
                property_title=prop.title,
                amount_remaining=amount_remaining,
                due_date=payment.due_date,
                days_overdue=days_overdue,
                stage=stage,
                tone=default_tone,
                payment_history_summary=history_summary,
            )

            reminder = Reminder(
                payment_id=payment.id,
                tenant_id=tenant.id,
                stage=stage,
                channel="EMAIL",
                tone=default_tone,
                message=message,
                ai_generated=ai_generated,
                status="QUEUED",
            )
            created = self.repo.create(reminder)
            created_count += 1

            if auto_send:
                sent = self.send_reminder(created.id)
                if sent.status == "SENT":
                    sent_count += 1

        return ReminderRunResponse(
            created_count=created_count,
            sent_count=sent_count,
            skipped_count=skipped_count,
        )
