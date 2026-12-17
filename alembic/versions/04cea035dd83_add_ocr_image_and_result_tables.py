
"""add OCR image and result tables

Revision ID: 04cea035dd83
Revises: 88e00b242b78
Create Date: 2026-12-13 19:26:34.565931
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "04cea035dd83"
down_revision: Union[str, Sequence[str], None] = "88e00b242b78"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create OCR image and result tables."""

    op.create_table(
        "inspection_images",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("inspection_id", sa.Integer(), nullable=False),
        sa.Column("uploaded_by", sa.Integer(), nullable=False),
        sa.Column("object_key", sa.String(length=500), nullable=False),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("mime_type", sa.String(length=100), nullable=False),
        sa.Column("file_size_bytes", sa.Integer(), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=True),
        sa.Column("image_role", sa.String(length=50), nullable=True),
        sa.Column("width_px", sa.Integer(), nullable=True),
        sa.Column("height_px", sa.Integer(), nullable=True),
        sa.Column("upload_status", sa.String(length=30), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["inspection_id"],
            ["inspections.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["uploaded_by"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "ix_inspection_images_id",
        "inspection_images",
        ["id"],
        unique=False,
    )
    op.create_index(
        "ix_inspection_images_inspection_id",
        "inspection_images",
        ["inspection_id"],
        unique=False,
    )
    op.create_index(
        "ix_inspection_images_uploaded_by",
        "inspection_images",
        ["uploaded_by"],
        unique=False,
    )

    op.create_table(
        "ocr_results",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("inspection_id", sa.Integer(), nullable=False),
        sa.Column("image_id", sa.Integer(), nullable=False),
        sa.Column("engine_name", sa.String(length=100), nullable=True),
        sa.Column("engine_version", sa.String(length=50), nullable=True),
        sa.Column("language_codes", sa.JSON(), nullable=True),
        sa.Column("raw_text", sa.Text(), nullable=True),
        sa.Column("fields_json", sa.JSON(), nullable=True),
        sa.Column("overall_confidence", sa.Float(), nullable=True),
        sa.Column("processing_status", sa.String(length=30), nullable=False),
        sa.Column("error_code", sa.String(length=100), nullable=True),
        sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["image_id"],
            ["inspection_images.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["inspection_id"],
            ["inspections.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "ix_ocr_results_id",
        "ocr_results",
        ["id"],
        unique=False,
    )
    op.create_index(
        "ix_ocr_results_image_id",
        "ocr_results",
        ["image_id"],
        unique=False,
    )
    op.create_index(
        "ix_ocr_results_inspection_id",
        "ocr_results",
        ["inspection_id"],
        unique=False,
    )


def downgrade() -> None:
    """Remove OCR image and result tables."""

    op.drop_index("ix_ocr_results_inspection_id", table_name="ocr_results")
    op.drop_index("ix_ocr_results_image_id", table_name="ocr_results")
    op.drop_index("ix_ocr_results_id", table_name="ocr_results")
    op.drop_table("ocr_results")

    op.drop_index(
        "ix_inspection_images_uploaded_by",
        table_name="inspection_images",
    )
    op.drop_index(
        "ix_inspection_images_inspection_id",
        table_name="inspection_images",
    )
    op.drop_index(
        "ix_inspection_images_id",
        table_name="inspection_images",
    )
    op.drop_table("inspection_images")
