"""Persistence and nearest-neighbor queries for documentation chunks."""

import re
from collections.abc import Sequence

from sqlalchemy import delete, func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db.errors import PersistenceQueryError, PersistenceWriteError
from app.db.models import ChunkRecord, SourceSyncManifest
from app.schemas.chunk import Chunk
from app.schemas.document import Document
from app.schemas.search import SearchResult
from app.retrieval.filters import source_scope


MAX_QUERY_TERMS = 32


class ChunkRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def search_by_embedding(self, embedding: Sequence[float], limit: int, source_id: str | None = None) -> list[SearchResult]:
        """Return closest chunks by cosine distance (lower distance is better)."""
        distance = ChunkRecord.embedding.cosine_distance(list(embedding)).label("distance")
        statement = select(ChunkRecord, distance)
        predicate = source_scope(source_id)
        if predicate is not None:
            statement = statement.where(predicate)
        statement = statement.order_by(distance, ChunkRecord.id).limit(limit)
        try:
            rows = self._session.execute(statement).all()
        except SQLAlchemyError as error:
            raise PersistenceQueryError("Database vector search failed.") from error
        return [
            SearchResult(
                id=str(chunk.id),
                content=chunk.content,
                source_id=chunk.source_id,
                document_path=chunk.document_path,
                source_url=chunk.source_url,
                heading_path=chunk.heading_path,
                score=1.0 - float(row_distance),
            )
            for chunk, row_distance in rows
        ]

    def search_by_text(self, query: str, limit: int, source_id: str | None = None) -> list[SearchResult]:
        """Return chunks matching any query term, ranked by how well they cover it.

        Natural-language questions rarely have every word in one passage, so terms
        are OR-ed; the English config stems them and drops stop words.
        """
        terms = list(dict.fromkeys(re.findall(r"[A-Za-z0-9]+", query.lower())))[:MAX_QUERY_TERMS]
        if not terms:
            return []
        text_query = func.to_tsquery("english", " | ".join(terms))
        rank = func.ts_rank_cd(ChunkRecord.search_vector, text_query).label("rank")
        statement = select(ChunkRecord, rank).where(ChunkRecord.search_vector.op("@@")(text_query))
        predicate = source_scope(source_id)
        if predicate is not None:
            statement = statement.where(predicate)
        statement = statement.order_by(rank.desc(), ChunkRecord.id).limit(limit)
        try:
            rows = self._session.execute(statement).all()
        except SQLAlchemyError as error:
            raise PersistenceQueryError("Database text search failed.") from error
        return [
            SearchResult(
                id=str(chunk.id),
                content=chunk.content,
                source_id=chunk.source_id,
                document_path=chunk.document_path,
                source_url=chunk.source_url,
                heading_path=chunk.heading_path,
                score=float(row_rank),
            )
            for chunk, row_rank in rows
        ]

    def synchronize_source(
        self,
        source_id: str,
        documents: Sequence[tuple[Document, Sequence[Chunk]]],
        *,
        resolved_commit: str | None = None,
        source_config: dict[str, object] | None = None,
        preflight_id: object | None = None,
        manifest_digest: str | None = None,
    ) -> None:
        """Atomically replace a source snapshot and record all indexed paths."""
        paths = [document.path for document, _ in documents]
        if len(paths) != len(set(paths)):
            raise ValueError("A source snapshot cannot contain duplicate document paths.")
        if any(document.source_id != source_id for document, _ in documents):
            raise ValueError("Every document in a source snapshot must have the same source ID.")
        if any(chunk.embedding is None for _, chunks in documents for chunk in chunks):
            raise ValueError("Every chunk must have an embedding before it is persisted.")

        try:
            # Replacing the complete source inside one transaction handles changed,
            # deleted, and renamed documents without leaving stale chunks behind.
            self._session.execute(
                delete(ChunkRecord).where(ChunkRecord.source_id == source_id)
            )
            self._session.add_all(
                [
                    ChunkRecord(
                        source_id=document.source_id,
                        document_path=document.path,
                        source_url=document.url,
                        heading_path=chunk.metadata.heading_path,
                        content=chunk.content,
                        chunk_index=chunk.metadata.chunk_index,
                        embedding=chunk.embedding,
                    )
                    for document, chunks in documents
                    for chunk in chunks
                ]
            )

            manifest = self._session.get(SourceSyncManifest, source_id)
            if manifest is None:
                self._session.add(
                    SourceSyncManifest(source_id=source_id, document_paths=paths, resolved_commit=resolved_commit, source_config=source_config, preflight_id=preflight_id, manifest_digest=manifest_digest)
                )
            else:
                manifest.document_paths = paths
                manifest.resolved_commit = resolved_commit
                manifest.source_config = source_config
                manifest.preflight_id = preflight_id
                manifest.manifest_digest = manifest_digest
                manifest.synced_at = func.now()

            self._session.commit()
        except Exception as error:
            self._session.rollback()
            raise PersistenceWriteError("Database source synchronization failed.") from error
