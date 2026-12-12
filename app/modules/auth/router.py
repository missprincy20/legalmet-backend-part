
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.core.config import settings
from app.core.dependencies import get_current_user

from app.models.user import User
from fastapi import Request

from app.modules.auth.schemas import (
    RegisterRequest,
    LoginRequest,
    RefreshRequest,
    LogoutRequest,
    UserResponse,
    TokenResponse
)

from app.modules.auth.service import (
    register_user,
    authenticate_user,
    create_user_session,
    rotate_refresh_token,
    revoke_refresh_token
)


router = APIRouter(prefix="/auth", tags=["Authentication"])


def serialize_user(user: User):

    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "phone": user.phone,
        "designation": user.designation,
        "department": user.department,
        "is_active": user.is_active,
        "roles": [role.name for role in user.roles]
    }


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED
)
def register(
    data: RegisterRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    user = register_user(
        db,
        data,
        request.client.host if request.client else None
    )

    return serialize_user(user)


@router.post("/login", response_model=TokenResponse)
def login(
    data: LoginRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    user = authenticate_user(
        db,
        str(data.email),
        data.password
    )

    access_token, refresh_token = create_user_session(
        db,
        user,
        request.client.host if request.client else None
    )

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        "user": serialize_user(user)
    }


@router.post("/refresh", response_model=TokenResponse)
def refresh(
    data: RefreshRequest,
    db: Session = Depends(get_db)
):

    user, access_token, refresh_token = rotate_refresh_token(
        db,
        data.refresh_token
    )

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        "user": serialize_user(user)
    }


@router.post("/logout")
def logout(
    data: LogoutRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    revoke_refresh_token(
        db,
        data.refresh_token,
        request.client.host if request.client else None
    )

    return {
        "message": "Logged out successfully"
    }


@router.get("/me", response_model=UserResponse)
def get_profile(
    current_user: User = Depends(get_current_user)
):

    return serialize_user(current_user)
