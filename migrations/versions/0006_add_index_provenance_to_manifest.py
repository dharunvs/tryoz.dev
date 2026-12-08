"""Record the source configuration and resolved revision used by an index.

Revision ID: 0006_add_index_provenance_to_manifest
Revises: 0005_add_ingestion_progress_events
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "0006_index_provenance"
down_revision = "0005_progress_events"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("source_sync_manifests", sa.Column("resolved_commit", sa.String(length=40)))
    op.add_column("source_sync_manifests", sa.Column("source_config", postgresql.JSONB()))


def downgrade() -> None:
    op.drop_column("source_sync_manifests", "source_config")
    op.drop_column("source_sync_manifests", "resolved_commit")
