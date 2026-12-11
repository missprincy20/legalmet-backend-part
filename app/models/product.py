
from datetime import datetime, timezone

from sqlalchemy import (
    Column, Integer, Numeric, String, Text, Float,
    DateTime, ForeignKey, JSON
)
from sqlalchemy.orm import relationship

from app.db.base import Base


class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)

    inspection_id = Column(
        Integer,
        ForeignKey("inspections.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    product_name = Column(String(255), nullable=True)
    manufacturer = Column(String(255), nullable=True)

    net_quantity = Column(String(100), nullable=True)
    mrp = Column(Numeric(12, 2), nullable=True)

    manufacturing_date = Column(String(100), nullable=True)
    expiry_date = Column(String(100), nullable=True)

    consumer_care_details = Column(Text, nullable=True)
    unit_sale_price = Column(Numeric(12, 2), nullable=True)

    original_image_path = Column(String(500), nullable=True)
    processed_image_path = Column(String(500), nullable=True)

    extracted_data = Column(JSON, nullable=True)
    ocr_text = Column(Text, nullable=True)
    ocr_confidence = Column(Float, nullable=True)

    compliance_status = Column(String(30), nullable=True)
    compliance_score = Column(Float, nullable=True)
    compliance_result = Column(JSON, nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    inspection = relationship(
        "Inspection",
        back_populates="products"
    )
