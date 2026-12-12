
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.user import User
from app.models.inspection import Inspection
from app.models.product import Product


def get_dashboard_stats(db: Session, current_user: User):

    user_roles = {
        role.name.lower() for role in current_user.roles
    }

    if "admin" in user_roles:
        role = "admin"

        inspection_query = db.query(Inspection)
        user_query = db.query(User)

    elif "supervisor" in user_roles:
        role = "supervisor"

        if current_user.department:
            inspection_query = (
                db.query(Inspection)
                .join(User, Inspection.officer_id == User.id)
                .filter(User.department == current_user.department)
            )

            user_query = db.query(User).filter(
                User.department == current_user.department
            )
        else:
            inspection_query = db.query(Inspection).filter(
                Inspection.officer_id == current_user.id
            )

            user_query = db.query(User).filter(
                User.id == current_user.id
            )

    elif "officer" in user_roles:
        role = "officer"

        inspection_query = db.query(Inspection).filter(
            Inspection.officer_id == current_user.id
        )

        user_query = db.query(User).filter(
            User.id == current_user.id
        )

    else:
        raise ValueError("User does not have a valid dashboard role")

    total_users = user_query.count()

    total_inspections = inspection_query.count()

    pending_inspections = inspection_query.filter(
        Inspection.status == "pending"
    ).count()

    completed_inspections = inspection_query.filter(
        Inspection.status == "completed"
    ).count()

    rejected_inspections = inspection_query.filter(
        Inspection.status == "rejected"
    ).count()

    total_products = (
        db.query(func.count(Product.id))
        .join(Inspection, Product.inspection_id == Inspection.id)
        .filter(
            Inspection.id.in_(
                inspection_query.with_entities(Inspection.id)
            )
        )
        .scalar()
    ) or 0

    return {
        "role": role,
        "total_users": total_users,
        "total_inspections": total_inspections,
        "pending_inspections": pending_inspections,
        "completed_inspections": completed_inspections,
        "rejected_inspections": rejected_inspections,
        "total_products": total_products
    }


