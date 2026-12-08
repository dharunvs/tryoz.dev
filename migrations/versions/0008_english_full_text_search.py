"""Use the English text-search config so full-text matching stems words and drops stop words.

Revision ID: 0008_english_full_text_search
Revises: 0007_repository_preflights
"""

from alembic import op

revision = "0008_english_full_text_search"
down_revision = "0007_repository_preflights"
branch_labels = None
depends_on = None


def _replace(config: str) -> None:
    op.execute("DROP INDEX IF EXISTS ix_chunks_search_vector")
    op.execute("ALTER TABLE chunks DROP COLUMN search_vector")
    op.execute(
        "ALTER TABLE chunks ADD COLUMN search_vector tsvector "
        "GENERATED ALWAYS AS ("
        f"to_tsvector('{config}', coalesce(heading_path::text, '') || ' ' || content)"
        ") STORED NOT NULL"
    )
    op.execute("CREATE INDEX ix_chunks_search_vector ON chunks USING gin (search_vector)")


def upgrade() -> None:
    _replace("english")


def downgrade() -> None:
    _replace("simple")
