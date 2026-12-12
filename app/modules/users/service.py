
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.inspection import Inspection


def serialize_user(user: User):
    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "phone": user.phone,
        "designation": user.designation,
        "department": user.department,
        "is_active": user.is_active,
        "is_verified": user.is_verified,
        "created_at": user.created_at,
        "roles": [role.name for role in user.roles]
    }


def get_all_users(
    db: Session,
    current_user: User,
    skip: int = 0,
    limit: int = 50
):
    query = db.query(User)

    user_roles = {role.name.lower() for role in current_user.roles}

    if "admin" not in user_roles:
        query = query.filter(
            User.department == current_user.department
        )

    query = query.order_by(User.id)

    total = query.count()
    users = query.offset(skip).limit(limit).all()

    return {
        "total": total,
        "users": [serialize_user(user) for user in users]
    }


def get_user_by_id(db: Session, user_id: int):
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        return None

    return serialize_user(user)
