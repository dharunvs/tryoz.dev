"""Track the document paths in each successfully indexed source snapshot.

Revision ID: 0003_add_source_sync_manifests
Revises: 0002_add_full_text_search
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0003_add_source_sync_manifests"
down_revision = "0002_add_full_text_search"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "source_sync_manifests",
        sa.Column("source_id", sa.String(length=255), primary_key=True, nullable=False),
        sa.Column("document_paths", postgresql.JSONB(), nullable=False),
        sa.Column(
            "synced_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_table("source_sync_manifests")
