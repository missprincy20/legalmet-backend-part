
from datetime import datetime, timedelta, timezone


from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.role import Role
from app.models.refresh_token import RefreshToken
from app.modules.activity_logs.service import create_activity_log

from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    generate_refresh_token,
    hash_refresh_token
)

from app.core.config import settings



def register_user(db: Session, data, client_ip: str | None = None):

    existing_user = db.query(User).filter(
        User.email == data.email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Email is already registered"
        )

    officer_role = db.query(Role).filter(
        Role.name == "officer"
    ).first()

    if not officer_role:
        officer_role = Role(
            name="officer",
            description="Standard inspection officer"
        )
        db.add(officer_role)
        db.flush()

    user = User(
        full_name=data.full_name,
        email=str(data.email).lower(),
        hashed_password=hash_password(data.password),
        phone=data.phone,
        designation=data.designation,
        department=data.department,
        roles=[officer_role]
    )

    db.add(user)
    db.flush()

    create_activity_log(
        db=db,
        user_id=user.id,
        action="USER_REGISTERED",
        entity_type="user",
        entity_id=user.id,
        description="New user registered",
        details={"email": user.email},
        ip_address=client_ip
    )

    db.commit()
    db.refresh(user)

    return user



def authenticate_user(db: Session, email: str, password: str):

    user = db.query(User).filter(
        User.email == email.lower()
    ).first()

    if not user or not verify_password(
        password,
        user.hashed_password
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is inactive"
        )

    return user



def create_user_session(
    db: Session,
    user: User,
    client_ip: str | None = None
):

    access_token = create_access_token(user.id)
    refresh_token = generate_refresh_token()

    expires_at = datetime.now(timezone.utc) + timedelta(
        days=settings.REFRESH_TOKEN_EXPIRE_DAYS
    )

    token_record = RefreshToken(
        user_id=user.id,
        token_hash=hash_refresh_token(refresh_token),
        expires_at=expires_at
    )

    db.add(token_record)

    create_activity_log(
        db=db,
        user_id=user.id,
        action="USER_LOGIN",
        entity_type="user",
        entity_id=user.id,
        description="User logged in successfully",
        details={"email": user.email},
        ip_address=client_ip
    )

    db.commit()

    return access_token, refresh_token



def rotate_refresh_token(db: Session, raw_token: str):

    token_hash = hash_refresh_token(raw_token)

    old_record = db.query(RefreshToken).filter(
        RefreshToken.token_hash == token_hash
    ).with_for_update().first()

    now = datetime.now(timezone.utc)

    if not old_record or old_record.is_revoked:
        raise HTTPException(
            status_code=401,
            detail="Invalid or revoked refresh token"
        )

    if old_record.expires_at <= now:
        raise HTTPException(
            status_code=401,
            detail="Refresh token has expired"
        )

    user = db.query(User).filter(
        User.id == old_record.user_id
    ).first()

    if not user or not user.is_active:
        raise HTTPException(
            status_code=401,
            detail="User account is unavailable"
        )

    old_record.is_revoked = True

    new_access_token = create_access_token(user.id)
    new_refresh_token = generate_refresh_token()

    new_record = RefreshToken(
        user_id=user.id,
        token_hash=hash_refresh_token(new_refresh_token),
        expires_at=now + timedelta(
            days=settings.REFRESH_TOKEN_EXPIRE_DAYS
        )
    )

    db.add(new_record)
    db.commit()

    return user, new_access_token, new_refresh_token


def revoke_refresh_token(
    db: Session,
    raw_token: str,
    ip_address: str | None = None
):
    record = db.query(RefreshToken).filter(
        RefreshToken.token_hash == hash_refresh_token(raw_token)
    ).first()

    if record and not record.is_revoked:
        record.is_revoked = True

        create_activity_log(
            db=db,
            user_id=record.user_id,
            action="USER_LOGOUT",
            entity_type="user",
            entity_id=record.user_id,
            description="User logged out successfully",
            ip_address=ip_address
        )

        db.commit()