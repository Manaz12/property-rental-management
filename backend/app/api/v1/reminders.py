from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_optional_tenant_id, require_admin
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.reminder import (
    ReminderOut,
    ReminderPreviewRequest,
    ReminderPreviewResponse,
    ReminderRegenerateRequest,
    ReminderRunResponse,
    ReminderUpdateMessage,
)
from app.services.reminder_service import ReminderService

router = APIRouter(prefix="/reminders", tags=["AI Reminders"])


@router.get(
    "",
    response_model=PaginatedResponse[ReminderOut],
    summary="List reminders",
    description="Admins see all reminders; tenants see only reminders sent to them.",
)
def list_reminders(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    tenant_id: Optional[int] = Query(default=None),
    stage: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[ReminderOut]:
    is_tenant, scoped_tenant_id = get_optional_tenant_id(current_user, db)
    if is_tenant and scoped_tenant_id is None:
        return PaginatedResponse(items=[], total=0, page=page, page_size=page_size, total_pages=1)
    effective_tenant_id = scoped_tenant_id if is_tenant else tenant_id
    return ReminderService(db).list_reminders(
        status_filter=status_filter,
        tenant_id=effective_tenant_id,
        stage=stage,
        page=page,
        page_size=page_size,
        owner_id=None if is_tenant else current_user.id,
    )


@router.post(
    "/preview",
    response_model=ReminderPreviewResponse,
    summary="Preview AI-generated reminder",
    description="Generates a personalized rent reminder using Gemini (with template fallback) without sending it.",
)
def preview_reminder(
    payload: ReminderPreviewRequest,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ReminderPreviewResponse:
    return ReminderService(db).preview_reminder(payload)


@router.post(
    "/queue",
    response_model=ReminderOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create queued reminder from preview",
)
def queue_reminder(
    payload: ReminderPreviewRequest,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ReminderOut:
    return ReminderService(db).create_queued_reminder_from_preview(payload)


@router.put(
    "/{reminder_id}",
    response_model=ReminderOut,
    summary="Edit queued reminder message",
)
def update_reminder_message(
    reminder_id: int,
    payload: ReminderUpdateMessage,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ReminderOut:
    return ReminderService(db).update_message(reminder_id, payload)


@router.post(
    "/{reminder_id}/regenerate",
    response_model=ReminderOut,
    summary="Regenerate reminder message with AI",
)
def regenerate_reminder(
    reminder_id: int,
    payload: ReminderRegenerateRequest = ReminderRegenerateRequest(),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ReminderOut:
    return ReminderService(db).regenerate_reminder(reminder_id, payload)


@router.post(
    "/{reminder_id}/send",
    response_model=ReminderOut,
    summary="Send reminder now",
)
def send_reminder(
    reminder_id: int,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ReminderOut:
    return ReminderService(db).send_reminder(reminder_id)


@router.post(
    "/run",
    response_model=ReminderRunResponse,
    summary="Run daily reminder job manually",
    description="Evaluates all unpaid invoices against stage rules, generates AI messages (idempotently), and dispatches them.",
)
def run_reminder_job(
    auto_send: bool = Query(default=True),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ReminderRunResponse:
    return ReminderService(db).run_daily_reminders(auto_send=auto_send, owner_id=admin.id)
