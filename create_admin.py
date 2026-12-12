
from getpass import getpass

from app.db.session import SessionLocal
from app.core.security import hash_password
from app.models.user import User
from app.models.role import Role


def create_admin():
    db = SessionLocal()

    try:
        full_name = input("Admin full name: ").strip()
        email = input("Admin email: ").strip().lower()
        password = getpass("Admin password: ")
        confirm_password = getpass("Confirm password: ")

        if not full_name or not email:
            print("Name and email are required.")
            return

        if len(password) < 8:
            print("Password must contain at least 8 characters.")
            return

        if password != confirm_password:
            print("Passwords do not match.")
            return

        existing_user = db.query(User).filter(
            User.email == email
        ).first()

        if existing_user:
            print("This email is already registered.")
            return

        admin_role = db.query(Role).filter(
            Role.name == "admin"
        ).first()

        if not admin_role:
            print("Admin role not found. Run seed_roles first.")
            return

        admin = User(
            full_name=full_name,
            email=email,
            hashed_password=hash_password(password),
            designation="System Administrator",
            department="Legal Metrology",
            is_active=True,
            is_verified=True,
            roles=[admin_role]
        )

        db.add(admin)
        db.commit()

        print("Admin account created successfully.")
        print("Admin ID:", admin.id)
        print("Admin Email:", admin.email)

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    create_admin()
