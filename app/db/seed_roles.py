
from app.db.session import SessionLocal
from app.models.role import Role
import app.models


DEFAULT_ROLES = {
    "admin": "System administrator",
    "officer": "Legal metrology inspection officer",
    "supervisor": "Inspection supervisor"
}


def seed_roles():

    db = SessionLocal()

    try:
        for name, description in DEFAULT_ROLES.items():

            existing = db.query(Role).filter(
                Role.name == name
            ).first()

            if not existing:
                db.add(
                    Role(
                        name=name,
                        description=description
                    )
                )

        db.commit()
        print("Default roles seeded successfully.")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_roles()
