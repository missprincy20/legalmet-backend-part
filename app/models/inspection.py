
from datetime import datetime, timezone

from sqlalchemy import (
    Column, Integer, String, Text, DateTime,
    ForeignKey, Float
)
from sqlalchemy.orm import relationship

from app.db.base import Base


class Inspection(Base):
    __tablename__ = "inspections"

    id = Column(Integer, primary_key=True, index=True)

    inspection_number = Column(
        String(50),
        unique=True,
        nullable=True,
        index=True
    )

    officer_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    location = Column(String(255), nullable=True)
    remarks = Column(Text, nullable=True)

    status = Column(
        String(30),
        default="pending",
        nullable=False
    )

    compliance_status = Column(
        String(30),
        nullable=True
    )

    compliance_score = Column(Float, nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    officer = relationship(
        "User",
        back_populates="inspections"
    )

    products = relationship(
        "Product",
        back_populates="inspection",
        cascade="all, delete-orphan"
    )
