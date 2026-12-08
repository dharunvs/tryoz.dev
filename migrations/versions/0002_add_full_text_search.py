"""Add native PostgreSQL full-text search for hybrid retrieval.

Revision ID: 0002_add_full_text_search
Revises: 0001_create_chunks
"""

from alembic import op

revision = "0002_add_full_text_search"
down_revision = "0001_create_chunks"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE chunks ADD COLUMN search_vector tsvector "
        "GENERATED ALWAYS AS ("
        "to_tsvector('simple', coalesce(heading_path::text, '') || ' ' || content)"
        ") STORED NOT NULL"
    )
    op.execute("CREATE INDEX ix_chunks_search_vector ON chunks USING gin (search_vector)")


def downgrade() -> None:
    op.drop_index("ix_chunks_search_vector", table_name="chunks")
    op.drop_column("chunks", "search_vector")
