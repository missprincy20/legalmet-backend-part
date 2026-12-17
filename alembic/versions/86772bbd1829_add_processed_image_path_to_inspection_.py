"""add processed image path to inspection images

Revision ID: 86772bbd1829
Revises: 04cea035dd83
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "86772bbd1829"
down_revision: Union[str, Sequence[str], None] = "04cea035dd83"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "inspection_images",
        sa.Column(
            "processed_image_path",
            sa.String(length=500),
            nullable=True
        )
    )


def downgrade() -> None:
    op.drop_column(
        "inspection_images",
        "processed_image_path"
    )
