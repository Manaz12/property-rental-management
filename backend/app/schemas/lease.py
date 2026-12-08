from __future__ import annotations

from datetime import date, datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator

LeaseStatus = Literal["ACTIVE", "ENDED", "TERMINATED"]


class LeaseCreate(BaseModel):
    property_id: int = Field(..., gt=0)
    tenant_id: int = Field(..., gt=0)
    start_date: date
    end_date: date
    monthly_rent: float = Field(..., gt=0)
    due_day_of_month: int = Field(default=1, ge=1, le=28)
    deposit_paid: float = Field(default=0.0, ge=0)

    @model_validator(mode="after")
    def validate_dates(self) -> "LeaseCreate":
        if self.end_date <= self.start_date:
            raise ValueError("end_date must be after start_date")
        return self


class LeaseUpdate(BaseModel):
    end_date: Optional[date] = None
    monthly_rent: Optional[float] = Field(default=None, gt=0)
    due_day_of_month: Optional[int] = Field(default=None, ge=1, le=28)
    deposit_paid: Optional[float] = Field(default=None, ge=0)


class LeaseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    property_id: int
    tenant_id: int
    start_date: date
    end_date: date
    monthly_rent: float
    due_day_of_month: int
    deposit_paid: float
    status: str
    created_at: datetime
    property_title: Optional[str] = None
    tenant_name: Optional[str] = None
    tenant_email: Optional[str] = None
