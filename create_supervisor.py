
from getpass import getpass

from app.db.session import SessionLocal
from app.core.security import hash_password
from app.models.user import User
from app.models.role import Role


def create_supervisor():
    db = SessionLocal()

    try:
        full_name = input("Supervisor full name: ").strip()
        email = input("Supervisor email: ").strip().lower()
        department = input("Department: ").strip()

        password = getpass("Supervisor password: ")
        confirm_password = getpass("Confirm password: ")

        if not full_name or not email or not department:
            print("Name, email and department are required.")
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

        supervisor_role = db.query(Role).filter(
            Role.name == "supervisor"
        ).first()

        if not supervisor_role:
            print("Supervisor role not found. Run seed_roles first.")
            return

        supervisor = User(
            full_name=full_name,
            email=email,
            hashed_password=hash_password(password),
            designation="Inspection Supervisor",
            department=department,
            is_active=True,
            is_verified=True,
            roles=[supervisor_role]
        )

        db.add(supervisor)
        db.commit()
        db.refresh(supervisor)

        print("Supervisor account created successfully.")
        print("Supervisor ID:", supervisor.id)
        print("Supervisor Email:", supervisor.email)
        print("Department:", supervisor.department)

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    create_supervisor()
