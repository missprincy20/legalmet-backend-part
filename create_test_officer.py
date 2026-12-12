
from getpass import getpass

from app.db.session import SessionLocal
from app.core.security import hash_password
from app.models.user import User
from app.models.role import Role


def create_test_officer():
    db = SessionLocal()

    try:
        full_name = "Test Officer 2"
        email = "officer2@example.com"
        department = "Consumer Affairs"

        if db.query(User).filter(User.email == email).first():
            print("Test officer already exists.")
            return

        password = getpass("Enter test officer password: ")
        confirm_password = getpass("Confirm password: ")

        if len(password) < 8:
            print("Password must contain at least 8 characters.")
            return

        if password != confirm_password:
            print("Passwords do not match.")
            return

        officer_role = db.query(Role).filter(
            Role.name == "officer"
        ).first()

        if not officer_role:
            print("Officer role not found.")
            return

        officer = User(
            full_name=full_name,
            email=email,
            hashed_password=hash_password(password),
            designation="Inspection Officer",
            department=department,
            is_active=True,
            is_verified=True,
            roles=[officer_role]
        )

        db.add(officer)
        db.commit()
        db.refresh(officer)

        print("Test officer created successfully.")
        print("ID:", officer.id)
        print("Email:", officer.email)
        print("Department:", officer.department)

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    create_test_officer()
