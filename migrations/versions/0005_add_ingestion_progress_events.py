"""Add durable run progress and cancellation state.

Revision ID: 0005_add_ingestion_progress_events
Revises: 0004_add_sources_and_ingestion_runs
"""

from alembic import op
import sqlalchemy as sa


revision = "0005_progress_events"
down_revision = "0004_sources_runs"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("ingestion_runs", sa.Column("resolved_commit", sa.String(length=40)))
    op.add_column(
        "ingestion_runs",
        sa.Column("cancel_requested", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.create_table(
        "ingestion_progress_events",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("run_id", sa.UUID(), nullable=False),
        sa.Column("stage", sa.String(length=64)),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_ingestion_progress_events_run_id", "ingestion_progress_events", ["run_id"])


def downgrade() -> None:
    op.drop_index("ix_ingestion_progress_events_run_id", table_name="ingestion_progress_events")
    op.drop_table("ingestion_progress_events")
    op.drop_column("ingestion_runs", "cancel_requested")
    op.drop_column("ingestion_runs", "resolved_commit")
