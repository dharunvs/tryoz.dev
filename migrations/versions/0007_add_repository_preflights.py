"""Persist immutable repository preflight reports.

Revision ID: 0007_repository_preflights
Revises: 0006_index_provenance
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0007_repository_preflights"
down_revision = "0006_index_provenance"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("sources", sa.Column("selection_policy", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")))
    op.add_column("ingestion_runs", sa.Column("preflight_id", postgresql.UUID(as_uuid=True)))
    op.add_column("ingestion_runs", sa.Column("manifest_digest", sa.String(length=64)))
    op.create_index("ix_ingestion_runs_preflight_id", "ingestion_runs", ["preflight_id"])
    op.add_column("source_sync_manifests", sa.Column("preflight_id", postgresql.UUID(as_uuid=True)))
    op.add_column("source_sync_manifests", sa.Column("manifest_digest", sa.String(length=64)))
    op.create_table("repository_preflights",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True), sa.Column("source_id", sa.String(length=255)),
        sa.Column("status", sa.String(length=32), nullable=False), sa.Column("schema_version", sa.Integer(), nullable=False),
        sa.Column("source_config", postgresql.JSONB(), nullable=False), sa.Column("source_config_digest", sa.String(length=64), nullable=False),
        sa.Column("resolved_commit", sa.String(length=40), nullable=False), sa.Column("manifest_digest", sa.String(length=64), nullable=False, unique=True),
        sa.Column("report", postgresql.JSONB(), nullable=False), sa.Column("limit_overrides", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")), sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("approved_at", sa.DateTime(timezone=True)), sa.Column("consumed_at", sa.DateTime(timezone=True)))
    op.create_index("ix_repository_preflights_source_id", "repository_preflights", ["source_id"])


def downgrade() -> None:
    op.drop_table("repository_preflights")
    op.drop_column("source_sync_manifests", "manifest_digest"); op.drop_column("source_sync_manifests", "preflight_id")
    op.drop_index("ix_ingestion_runs_preflight_id", table_name="ingestion_runs"); op.drop_column("ingestion_runs", "manifest_digest"); op.drop_column("ingestion_runs", "preflight_id")
    op.drop_column("sources", "selection_policy")
