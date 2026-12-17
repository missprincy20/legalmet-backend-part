
from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    ForeignKey,
)

from sqlalchemy.orm import relationship

from app.db.base import Base


class InspectionImage(Base):
    __tablename__ = "inspection_images"

    id = Column(Integer, primary_key=True, index=True)

    inspection_id = Column(
        Integer,
        ForeignKey("inspections.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    uploaded_by = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    object_key = Column(String(500), nullable=False)
    processed_image_path = Column(String(500), nullable=True)

    original_filename = Column(String(255), nullable=False)
    mime_type = Column(String(100), nullable=False)
    file_size_bytes = Column(Integer, nullable=False)

    sha256 = Column(String(64), nullable=True)
    image_role = Column(String(50), nullable=True)

    width_px = Column(Integer, nullable=True)
    height_px = Column(Integer, nullable=True)

    upload_status = Column(
        String(30),
        default="uploaded",
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    inspection = relationship("Inspection")
    uploader = relationship("User")

    ocr_results = relationship(
        "OCRResult",
        back_populates="image",
        cascade="all, delete-orphan"
    )
