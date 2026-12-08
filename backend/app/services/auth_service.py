from __future__ import annotations

from fastapi import status
from sqlalchemy.orm import Session

from app.core.exceptions import AppException
from app.core.security import create_access_token, hash_password, verify_password
from app.repositories.tenant_repo import TenantRepository
from app.repositories.user_repo import UserRepository
from app.schemas.auth import TokenResponse, UserLogin, UserOut, UserRegister


class AuthService:
    def __init__(self, db: Session) -> None:
        self.user_repo = UserRepository(db)
        self.tenant_repo = TenantRepository(db)

    def register(self, payload: UserRegister) -> TokenResponse:
        existing = self.user_repo.get_by_email(payload.email)
        if existing:
            raise AppException(
                status_code=status.HTTP_409_CONFLICT,
                code="EMAIL_ALREADY_EXISTS",
                message="An account with this email already exists.",
            )

        user = self.user_repo.create(
            email=payload.email,
            hashed_password=hash_password(payload.password),
            full_name=payload.full_name,
            role=payload.role,
        )

        # Link to existing tenant record if email matches and unlinked
        tenant = self.tenant_repo.get_by_email(payload.email)
        if tenant and tenant.user_id is None:
            tenant.user_id = user.id
            self.tenant_repo.update(tenant)

        token = create_access_token(subject=str(user.id), role=user.role)
        user_out = self.to_user_out(user.id)
        return TokenResponse(access_token=token, user=user_out)

    def login(self, payload: UserLogin) -> TokenResponse:
        user = self.user_repo.get_by_email(payload.email)
        if not user or not verify_password(payload.password, user.hashed_password):
            raise AppException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                code="INVALID_CREDENTIALS",
                message="Invalid email or password.",
            )
        if not user.is_active:
            raise AppException(
                status_code=status.HTTP_403_FORBIDDEN,
                code="USER_INACTIVE",
                message="User account is inactive.",
            )

        token = create_access_token(subject=str(user.id), role=user.role)
        user_out = self.to_user_out(user.id)
        return TokenResponse(access_token=token, user=user_out)

    def to_user_out(self, user_id: int) -> UserOut:
        user = self.user_repo.get_by_id(user_id)
        if not user:
            raise AppException(
                status_code=status.HTTP_404_NOT_FOUND,
                code="USER_NOT_FOUND",
                message="User not found.",
            )
        tenant = self.tenant_repo.get_by_user_id(user.id)
        return UserOut(
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            role=user.role,
            is_active=user.is_active,
            created_at=user.created_at,
            tenant_id=tenant.id if tenant else None,
        )
