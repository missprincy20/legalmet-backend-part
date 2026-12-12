
from sqlalchemy.orm import Session

from app.models.activity_log import ActivityLog
from app.models.user import User


def create_activity_log(
    db: Session,
    user_id: int | None,
    action: str,
    entity_type: str | None = None,
    entity_id: int | str | None = None,
    description: str | None = None,
    details: dict | None = None,
    ip_address: str | None = None
):
    log = ActivityLog(
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id is not None else None,
        description=description,
        details=details,
        ip_address=ip_address
    )

    db.add(log)
    db.flush()

    return log


def get_accessible_logs(
    db: Session,
    current_user: User
):
    roles = {role.name.lower() for role in current_user.roles}

    query = db.query(ActivityLog)

    if "admin" in roles:
        return query

    query = query.outerjoin(
        User,
        ActivityLog.user_id == User.id
    )

    if "supervisor" in roles:
        if not current_user.department:
            return query.filter(ActivityLog.id == -1)

        return query.filter(
            User.department == current_user.department
        )

    return query.filter(
        ActivityLog.user_id == current_user.id
    )


def get_all_activity_logs(
    db: Session,
    current_user: User,
    skip: int = 0,
    limit: int = 50
):
    query = get_accessible_logs(db, current_user)

    total = query.count()

    logs = (
        query
        .order_by(ActivityLog.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    return {
        "total": total,
        "logs": logs
    }


def get_activity_log_by_id(
    db: Session,
    current_user: User,
    log_id: int
):
    return get_accessible_logs(
        db,
        current_user
    ).filter(
        ActivityLog.id == log_id
    ).first()
