
from urllib import request

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.core.dependencies import require_roles
from app.models.user import User
from app.models.role import Role
from fastapi import Request
from app.modules.activity_logs.service import create_activity_log

from app.modules.users.schemas import (
    AdminUserResponse,
    UserListResponse,
    UserStatusUpdate,
    UserRolesUpdate
)

from app.modules.users.service import (
    get_all_users,
    get_user_by_id
)


router = APIRouter(
    prefix="/users",
    tags=["Users"]
)


@router.get("", response_model=UserListResponse)
def list_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    current_user: User = Depends(
        require_roles("admin", "supervisor")
    ),
    db: Session = Depends(get_db)
):
    return get_all_users(db, current_user, skip, limit)


@router.get("/{user_id}", response_model=AdminUserResponse)
def user_details(
    user_id: int,
    current_user: User = Depends(
        require_roles("admin", "supervisor", "officer")
    ),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    roles = {role.name.lower() for role in current_user.roles}

    if "admin" not in roles:
        if "supervisor" in roles:
            if user.department != current_user.department:
                raise HTTPException(
                    status_code=403,
                    detail="You cannot access users outside your department"
                )
        elif user.id != current_user.id:
            raise HTTPException(
                status_code=403,
                detail="You can only access your own profile"
            )

    return get_user_by_id(db, user_id)


@router.patch("/{user_id}/status")
def update_user_status(
    user_id: int,
    data: UserStatusUpdate,
    request: Request,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    user.is_active = data.is_active

    create_activity_log(
        db=db,
        user_id=current_user.id,
        action="USER_STATUS_UPDATED",
        entity_type="user",
        entity_id=user.id,
        description="User account status updated",
        details={
            "target_email": user.email,
            "is_active": user.is_active
        },
        ip_address=request.client.host if request.client else None
    )

    db.commit()
    db.refresh(user)

    return {
        "message": "User status updated successfully",
        "user_id": user.id,
        "is_active": user.is_active
    }


@router.patch("/{user_id}/roles")
def update_user_roles(
    user_id: int,
    data: UserRolesUpdate,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    requested_roles = {
        role_name.strip().lower() for role_name in data.roles
    }

    if not requested_roles or "" in requested_roles:
        raise HTTPException(
            status_code=400,
            detail="At least one valid role is required"
        )

    roles = db.query(Role).filter(
        Role.name.in_(requested_roles)
    ).all()

    found_roles = {role.name.lower() for role in roles}

    if found_roles != requested_roles:
        raise HTTPException(
            status_code=400,
            detail="One or more roles do not exist"
        )

    user.roles = roles

    create_activity_log(
        db=db,
        user_id=current_user.id,
        action="USER_ROLE_UPDATED",
        entity_type="user",
        entity_id=user.id,
        description="User roles updated",
        details={
            "target_email": user.email,
            "roles": [role.name for role in roles]
        },
        ip_address=request.client.host if request.client else None
    )

    db.commit()
    db.refresh(user)

    return {
        "message": "User roles updated successfully",
        "user_id": user.id,
        "roles": [role.name for role in user.roles]
    }
