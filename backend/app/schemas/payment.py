from __future__ import annotations

from datetime import date, datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

PaymentMethod = Literal["CASH", "UPI", "BANK_TRANSFER", "CARD", "CHEQUE"]
PaymentStatus = Literal["PENDING", "PAID", "PARTIAL", "OVERDUE", "VOID"]


class PaymentCreate(BaseModel):
    lease_id: int = Field(..., gt=0)
    amount_due: float = Field(..., gt=0)
    due_date: date
    notes: Optional[str] = None


class PaymentUpdate(BaseModel):
    amount_due: Optional[float] = Field(default=None, gt=0)
    due_date: Optional[date] = None
    method: Optional[PaymentMethod] = None
    reference_no: Optional[str] = Field(default=None, max_length=100)
    notes: Optional[str] = None


class PaymentRecordRequest(BaseModel):
    amount_paid: float = Field(..., gt=0, examples=[2500.0])
    paid_date: Optional[date] = None
    method: PaymentMethod = Field(..., examples=["BANK_TRANSFER"])
    reference_no: Optional[str] = Field(default=None, max_length=100, examples=["TXN-90210"])
    notes: Optional[str] = None


class PaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    lease_id: int
    amount_due: float
    amount_paid: float
    due_date: date
    paid_date: Optional[date] = None
    method: Optional[str] = None
    reference_no: Optional[str] = None
    status: str
    notes: Optional[str] = None
    created_at: datetime
    property_id: Optional[int] = None
    property_title: Optional[str] = None
    tenant_id: Optional[int] = None
    tenant_name: Optional[str] = None


class GenerateDuesResponse(BaseModel):
    created_count: int
    overdue_updated_count: int
    billing_month: str
