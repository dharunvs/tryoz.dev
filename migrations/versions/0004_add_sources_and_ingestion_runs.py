"""Persist source configurations and ingestion history.

Revision ID: 0004_add_sources_and_ingestion_runs
Revises: 0003_add_source_sync_manifests
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0004_sources_runs"
down_revision = "0003_add_source_sync_manifests"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "sources",
        sa.Column("id", sa.String(length=255), primary_key=True, nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("type", sa.String(length=32), nullable=False, server_default="repo_url"),
        sa.Column("url", sa.Text(), nullable=False),
        sa.Column("branch", sa.String(length=255)),
        sa.Column("version", sa.String(length=40)),
        sa.Column("include_globs", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("exclude_globs", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_table(
        "ingestion_runs",
        sa.Column("id", sa.UUID(), primary_key=True, nullable=False),
        sa.Column("source_id", sa.String(length=255), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="queued"),
        sa.Column("stage", sa.String(length=64)),
        sa.Column("message", sa.Text()),
        sa.Column("error", sa.Text()),
        sa.Column("documents_discovered", sa.Integer()),
        sa.Column("documents_indexed", sa.Integer()),
        sa.Column("chunks_indexed", sa.Integer()),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_ingestion_runs_source_id", "ingestion_runs", ["source_id"])


def downgrade() -> None:
    op.drop_index("ix_ingestion_runs_source_id", table_name="ingestion_runs")
    op.drop_table("ingestion_runs")
    op.drop_table("sources")
