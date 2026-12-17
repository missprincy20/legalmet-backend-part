
from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    Float,
    DateTime,
    ForeignKey,
    JSON,
)

from sqlalchemy.orm import relationship

from app.db.base import Base


class OCRResult(Base):
    __tablename__ = "ocr_results"

    id = Column(Integer, primary_key=True, index=True)

    inspection_id = Column(
        Integer,
        ForeignKey("inspections.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    image_id = Column(
        Integer,
        ForeignKey("inspection_images.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    engine_name = Column(String(100), nullable=True)
    engine_version = Column(String(50), nullable=True)

    language_codes = Column(JSON, nullable=True)

    raw_text = Column(Text, nullable=True)

    fields_json = Column(JSON, nullable=True)

    overall_confidence = Column(Float, nullable=True)

    processing_status = Column(
        String(30),
        default="pending",
        nullable=False
    )

    error_code = Column(String(100), nullable=True)

    processed_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    image = relationship(
        "InspectionImage",
        back_populates="ocr_results"
    )

    inspection = relationship("Inspection")
