"""Small, explicit retrieval filters shared by search entrypoints."""

from sqlalchemy.sql.elements import ColumnElement

from app.db.models import ChunkRecord


def source_scope(source_id: str | None) -> ColumnElement[bool] | None:
    """Return the database predicate for a selected source, if any."""
    return ChunkRecord.source_id == source_id if source_id else None
