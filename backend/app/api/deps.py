from __future__ import annotations

from typing import Optional

from fastapi import Depends, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.exceptions import AppException
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.user import User
from app.repositories.tenant_repo import TenantRepository
from app.repositories.user_repo import UserRepository

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if not credentials or not credentials.credentials:
        raise AppException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="NOT_AUTHENTICATED",
            message="Authentication credentials were not provided.",
        )

    payload = decode_access_token(credentials.credentials)
    if not payload or "sub" not in payload:
        raise AppException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="INVALID_TOKEN",
            message="Invalid or expired authentication token.",
        )

    user = UserRepository(db).get_by_id(int(payload["sub"]))
    if not user or not user.is_active:
        raise AppException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="USER_NOT_FOUND",
            message="User account not found or inactive.",
        )
    return user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != "ADMIN":
        raise AppException(
            status_code=status.HTTP_403_FORBIDDEN,
            code="FORBIDDEN",
            message="Administrator privileges are required for this action.",
        )
    return current_user


def get_optional_tenant_id(
    current_user: User,
    db: Session,
) -> tuple[bool, Optional[int]]:
    """Returns (is_tenant, tenant_id). For ADMIN: (False, None). For TENANT: (True, tenant.id or None)."""
    if current_user.role == "ADMIN":
        return False, None
    tenant = TenantRepository(db).get_by_user_id(current_user.id)
    return True, (tenant.id if tenant else None)


def resolve_tenant_scope(
    current_user: User,
    db: Session,
) -> Optional[int]:
    """Returns None for ADMIN (unrestricted), or the linked tenant_id for TENANT."""
    if current_user.role == "ADMIN":
        return None
    tenant = TenantRepository(db).get_by_user_id(current_user.id)
    if not tenant:
        raise AppException(
            status_code=status.HTTP_403_FORBIDDEN,
            code="TENANT_PROFILE_NOT_LINKED",
            message="No tenant profile is linked to this user account.",
        )
    return tenant.id
