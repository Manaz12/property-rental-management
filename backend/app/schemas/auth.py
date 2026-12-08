from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserRegister(BaseModel):
    email: EmailStr = Field(..., examples=["manager@example.com"])
    password: str = Field(..., min_length=6, max_length=128, examples=["SecurePass@123"])
    full_name: str = Field(..., min_length=2, max_length=255, examples=["Alex Morgan"])
    role: Literal["ADMIN", "TENANT"] = Field(default="TENANT", examples=["ADMIN"])


class UserLogin(BaseModel):
    email: EmailStr = Field(..., examples=["admin@demo.com"])
    password: str = Field(..., examples=["Admin@123"])


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    full_name: str
    role: str
    is_active: bool
    created_at: datetime
    tenant_id: Optional[int] = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
