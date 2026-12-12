
from uuid import uuid4

from sqlalchemy.orm import Session

from app.models.inspection import Inspection
from app.models.user import User
from app.modules.activity_logs.service import create_activity_log


def get_user_roles(user: User) -> set[str]:
    return {role.name.lower() for role in user.roles}


def get_accessible_inspections(
    db: Session,
    current_user: User
):
    roles = get_user_roles(current_user)

    query = db.query(Inspection).join(
        User,
        Inspection.officer_id == User.id
    )

    if "admin" in roles:
        return query

    if "supervisor" in roles:
        if not current_user.department:
            return query.filter(Inspection.id == -1)

        return query.filter(
            User.department == current_user.department
        )

    return query.filter(
        Inspection.officer_id == current_user.id
    )


def create_inspection(
    db: Session,
    current_user: User,
    data,
    ip_address: str | None = None
):
    inspection = Inspection(
        inspection_number=f"INS-{uuid4().hex[:12].upper()}",
        officer_id=current_user.id,
        location=data.location,
        remarks=data.remarks,
        status="pending"
    )

    db.add(inspection)
    db.flush()

    create_activity_log(
        db=db,
        user_id=current_user.id,
        action="INSPECTION_CREATED",
        entity_type="inspection",
        entity_id=inspection.id,
        description="New inspection created",
        details={
            "inspection_number": inspection.inspection_number,
            "location": inspection.location,
            "status": inspection.status
        },
        ip_address=ip_address
    )

    db.commit()
    db.refresh(inspection)

    return inspection


def get_all_inspections(
    db: Session,
    current_user: User,
    skip: int = 0,
    limit: int = 50
):
    query = get_accessible_inspections(db, current_user)

    total = query.count()

    inspections = (
        query
        .order_by(Inspection.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    return {
        "total": total,
        "inspections": inspections
    }


def get_inspection_by_id(
    db: Session,
    current_user: User,
    inspection_id: int
):
    return get_accessible_inspections(
        db,
        current_user
    ).filter(
        Inspection.id == inspection_id
    ).first()


def update_inspection(
    db: Session,
    inspection: Inspection,
    data,
    current_user: User,
    ip_address: str | None = None
):
    update_data = data.model_dump(exclude_unset=True)

    old_values = {
        field: getattr(inspection, field)
        for field in update_data
    }

    for field, value in update_data.items():
        setattr(inspection, field, value)

    create_activity_log(
        db=db,
        user_id=current_user.id,
        action="INSPECTION_UPDATED",
        entity_type="inspection",
        entity_id=inspection.id,
        description="Inspection details updated",
        details={
            "old_values": old_values,
            "new_values": update_data
        },
        ip_address=ip_address
    )

    db.commit()
    db.refresh(inspection)

    return inspection
