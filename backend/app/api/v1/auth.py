from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import TokenResponse, UserLogin, UserOut, UserRegister
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
    description="Creates a new ADMIN or TENANT user account and returns a JWT access token.",
)
def register(payload: UserRegister, db: Session = Depends(get_db)) -> TokenResponse:
    return AuthService(db).register(payload)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Authenticate user",
    description="Validates email and password and returns a JWT bearer token.",
)
def login(payload: UserLogin, db: Session = Depends(get_db)) -> TokenResponse:
    return AuthService(db).login(payload)


@router.get(
    "/me",
    response_model=UserOut,
    summary="Get current user profile",
    description="Returns the authenticated user's profile and linked tenant_id if applicable.",
)
def me(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserOut:
    return AuthService(db).to_user_out(current_user.id)
