from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class TenantBase(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=200, examples=["Jordan Lee"])
    email: EmailStr = Field(..., examples=["jordan.lee@example.com"])
    phone: str = Field(..., min_length=5, max_length=30, examples=["+1-555-0142"])
    id_proof_number: str = Field(..., min_length=3, max_length=100, examples=["DL-8841209"])
    emergency_contact: Optional[str] = Field(default=None, max_length=200, examples=["Sam Lee (+1-555-0199)"])
    notes: Optional[str] = Field(default=None)
    user_id: Optional[int] = Field(default=None)


class TenantCreate(TenantBase):
    pass


class TenantUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(default=None, min_length=5, max_length=30)
    id_proof_number: Optional[str] = Field(default=None, min_length=3, max_length=100)
    emergency_contact: Optional[str] = Field(default=None, max_length=200)
    notes: Optional[str] = None
    user_id: Optional[int] = None


class TenantOut(TenantBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime


class RiskScoreOut(BaseModel):
    tenant_id: int
    tenant_name: str
    risk_level: Literal["LOW", "MEDIUM", "HIGH"]
    score: int = Field(..., ge=0, le=100, description="0 = lowest risk, 100 = highest risk")
    total_payments: int
    late_or_overdue_count: int
    partial_count: int
    on_time_rate: float
    explanation: str
    ai_generated: bool
