from __future__ import annotations

from datetime import date, datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

PropertyType = Literal["apartment", "house", "commercial", "studio"]
PropertyStatus = Literal["AVAILABLE", "OCCUPIED", "MAINTENANCE"]


class PropertyBase(BaseModel):
    title: str = Field(..., min_length=2, max_length=200, examples=["Skyline Loft 4B"])
    address: str = Field(..., min_length=3, max_length=300, examples=["420 Market St, Apt 4B"])
    city: str = Field(..., min_length=2, max_length=100, examples=["San Francisco"])
    state: str = Field(..., min_length=2, max_length=100, examples=["CA"])
    postal_code: str = Field(..., min_length=2, max_length=20, examples=["94105"])
    property_type: PropertyType = Field(..., examples=["apartment"])
    bedrooms: int = Field(default=1, ge=0, le=50)
    bathrooms: float = Field(default=1.0, ge=0, le=50)
    area_sqft: int = Field(default=500, ge=50, le=100000)
    monthly_rent: float = Field(..., gt=0, examples=[2500.0])
    security_deposit: float = Field(..., ge=0, examples=[5000.0])
    status: PropertyStatus = Field(default="AVAILABLE")
    description: Optional[str] = Field(default=None, examples=["Bright corner unit with city views."])


class PropertyCreate(PropertyBase):
    pass


class PropertyUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=200)
    address: Optional[str] = Field(default=None, min_length=3, max_length=300)
    city: Optional[str] = Field(default=None, min_length=2, max_length=100)
    state: Optional[str] = Field(default=None, min_length=2, max_length=100)
    postal_code: Optional[str] = Field(default=None, min_length=2, max_length=20)
    property_type: Optional[PropertyType] = None
    bedrooms: Optional[int] = Field(default=None, ge=0, le=50)
    bathrooms: Optional[float] = Field(default=None, ge=0, le=50)
    area_sqft: Optional[int] = Field(default=None, ge=50, le=100000)
    monthly_rent: Optional[float] = Field(default=None, gt=0)
    security_deposit: Optional[float] = Field(default=None, ge=0)
    status: Optional[PropertyStatus] = None
    description: Optional[str] = None


class PropertyOut(PropertyBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime


class PropertyLeaseSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    tenant_id: int
    tenant_name: str
    tenant_email: str
    start_date: date
    end_date: date
    monthly_rent: float
    due_day_of_month: int
    status: str


class PropertyPaymentSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    lease_id: int
    amount_due: float
    amount_paid: float
    due_date: date
    paid_date: Optional[date] = None
    status: str
    method: Optional[str] = None


class PropertyDetailOut(PropertyOut):
    active_lease: Optional[PropertyLeaseSummary] = None
    payment_history: List[PropertyPaymentSummary] = []
