from __future__ import annotations

from datetime import date, datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

ReminderStage = Literal["BEFORE_DUE_3D", "DUE_TODAY", "OVERDUE_3D", "OVERDUE_7D"]
ReminderChannel = Literal["EMAIL", "IN_APP"]
ReminderTone = Literal["friendly", "neutral", "firm"]
ReminderStatus = Literal["QUEUED", "SENT", "FAILED"]


class ReminderPreviewRequest(BaseModel):
    payment_id: int = Field(..., gt=0)
    tone: Optional[ReminderTone] = None
    channel: ReminderChannel = "EMAIL"


class ReminderPreviewResponse(BaseModel):
    payment_id: int
    tenant_id: int
    tenant_name: str
    property_title: str
    amount_remaining: float
    due_date: date
    days_overdue: int
    stage: ReminderStage
    tone: ReminderTone
    channel: ReminderChannel
    message: str
    ai_generated: bool


class ReminderUpdateMessage(BaseModel):
    message: str = Field(..., min_length=10, max_length=2000)
    tone: Optional[ReminderTone] = None


class ReminderRegenerateRequest(BaseModel):
    tone: Optional[ReminderTone] = None


class ReminderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    payment_id: int
    tenant_id: int
    stage: str
    channel: str
    tone: str
    message: str
    ai_generated: bool
    status: str
    sent_at: Optional[datetime] = None
    error_message: Optional[str] = None
    created_at: datetime
    tenant_name: Optional[str] = None
    tenant_email: Optional[str] = None
    property_title: Optional[str] = None
    amount_remaining: Optional[float] = None
    due_date: Optional[date] = None


class ReminderRunResponse(BaseModel):
    created_count: int
    sent_count: int
    skipped_count: int
