"""Database models."""

from datetime import datetime
from uuid import UUID, uuid4

from pgvector.sqlalchemy import Vector
from sqlalchemy import Computed, DateTime, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR, UUID as PG_UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.config import get_settings


class Base(DeclarativeBase):
    """Base for all database models."""


class SourceRecord(Base):
    """A saved ingestion source configuration."""

    __tablename__ = "sources"

    id: Mapped[str] = mapped_column(String(255), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    type: Mapped[str] = mapped_column(String(32), nullable=False, default="repo_url")
    url: Mapped[str] = mapped_column(Text, nullable=False)
    branch: Mapped[str | None] = mapped_column(String(255))
    version: Mapped[str | None] = mapped_column(String(40))
    include_globs: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    exclude_globs: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    selection_policy: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )


class IngestionRun(Base):
    """A durable record of an attempted source ingestion."""

    __tablename__ = "ingestion_runs"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    source_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="queued")
    stage: Mapped[str | None] = mapped_column(String(64))
    message: Mapped[str | None] = mapped_column(Text)
    error: Mapped[str | None] = mapped_column(Text)
    documents_discovered: Mapped[int | None] = mapped_column(Integer)
    documents_indexed: Mapped[int | None] = mapped_column(Integer)
    chunks_indexed: Mapped[int | None] = mapped_column(Integer)
    resolved_commit: Mapped[str | None] = mapped_column(String(40))
    preflight_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), index=True)
    manifest_digest: Mapped[str | None] = mapped_column(String(64))
    cancel_requested: Mapped[bool] = mapped_column(nullable=False, default=False)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class IngestionProgressEvent(Base):
    """Append-only progress messages for a durable ingestion run."""

    __tablename__ = "ingestion_progress_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False, index=True)
    stage: Mapped[str | None] = mapped_column(String(64))
    message: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class SourceSyncManifest(Base):
    """The document paths included in the latest successful source sync."""

    __tablename__ = "source_sync_manifests"

    source_id: Mapped[str] = mapped_column(String(255), primary_key=True)
    document_paths: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    # The snapshot is deliberately stored with the manifest, rather than inferred
    # from the mutable source row, so operators can tell what retrieval uses.
    resolved_commit: Mapped[str | None] = mapped_column(String(40))
    source_config: Mapped[dict[str, object] | None] = mapped_column(JSONB)
    preflight_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True))
    manifest_digest: Mapped[str | None] = mapped_column(String(64))
    synced_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


class RepositoryPreflight(Base):
    """Immutable selection report awaiting or authorizing a repository sync."""

    __tablename__ = "repository_preflights"
    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    source_id: Mapped[str | None] = mapped_column(String(255), index=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="ready")
    schema_version: Mapped[int] = mapped_column(Integer, nullable=False)
    source_config: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)
    source_config_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    resolved_commit: Mapped[str] = mapped_column(String(40), nullable=False)
    manifest_digest: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    report: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)
    limit_overrides: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    consumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ChunkRecord(Base):
    """A searchable documentation chunk and its embedding."""

    __tablename__ = "chunks"
    __table_args__ = (
        UniqueConstraint("source_id", "document_path", "chunk_index", name="uq_chunks_source_path_index"),
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    source_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    document_path: Mapped[str] = mapped_column(Text, nullable=False)
    source_url: Mapped[str | None] = mapped_column(Text)
    heading_path: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    search_vector: Mapped[object] = mapped_column(
        TSVECTOR,
        Computed(
            "to_tsvector('english', coalesce(heading_path::text, '') || ' ' || content)",
            persisted=True,
        ),
        nullable=False,
    )
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    embedding: Mapped[list[float]] = mapped_column(
        Vector(get_settings().embedding_dimensions), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
