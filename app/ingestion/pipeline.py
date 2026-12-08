"""Minimal repository-to-pgvector ingestion pipeline."""

from __future__ import annotations

from dataclasses import dataclass
from itertools import islice
from collections.abc import Callable
from typing import Iterable

from app.db.repository import ChunkRepository
from app.ingestion.chunker import StructuralChunker
from app.ingestion.embedder import EmbeddingResponseError, Embedder
from app.ingestion.sources.repository import load_repository_source, preflight_repository_source
from app.schemas.chunk import Chunk
from app.schemas.document import Document
from app.schemas.source import Source


@dataclass(frozen=True, slots=True)
class IngestionReport:
    documents_discovered: int
    documents_ingested: int
    chunks_indexed: int
    documents_skipped: int
    documents_failed: int


class IngestionCancelled(RuntimeError):
    """Raised at the atomic-persistence boundary when a run was cancelled."""


class IngestionPipeline:
    """Chunk documents structurally, batch their embeddings, then persist them."""

    def __init__(
        self,
        repository: ChunkRepository,
        embedder: Embedder,
        chunker: StructuralChunker | None = None,
        embedding_batch_size: int = 64,
    ) -> None:
        if embedding_batch_size < 1:
            raise ValueError("embedding_batch_size must be positive")
        self._repository = repository
        self._embedder = embedder
        self._chunker = chunker or StructuralChunker()
        self._embedding_batch_size = embedding_batch_size

    def ingest_repository(self, source: Source) -> IngestionReport:
        # Selection and limits are resolved before a single document blob is
        # loaded, chunked, or sent to the embedding provider.
        preflight = preflight_repository_source(source)
        return self.ingest_documents(
            load_repository_source(source, preflight=preflight),
            source_id=source.id or source.name,
            # Record the exact commit so citations and the catalog stay pinned.
            resolved_commit=preflight.inventory.resolved_commit,
            source_config={"url": str(source.url), "branch": source.branch},
        )

    def ingest_documents(
        self, documents: Iterable[Document], *, source_id: str | None = None,
        before_persist: Callable[[], bool] | None = None,
        resolved_commit: str | None = None,
        source_config: dict[str, object] | None = None,
        preflight_id: object | None = None,
        manifest_digest: str | None = None,
    ) -> IngestionReport:
        document_chunks: list[tuple[Document, list[Chunk]]] = []
        chunk_count = 0
        for document in documents:
            if before_persist and before_persist():
                raise IngestionCancelled("Sync cancelled while preparing embeddings.")
            chunks = self._chunker.chunk(document)
            self._embed_chunks(chunks, should_cancel=before_persist)
            document_chunks.append((document, chunks))
            chunk_count += len(chunks)

        if source_id is None:
            if not document_chunks:
                raise ValueError("source_id is required when ingesting an empty snapshot.")
            source_id = document_chunks[0][0].source_id

        # All chunks are intentionally prepared before this boundary. A caller
        # may cancel up to this point without exposing a partial source snapshot.
        if before_persist and before_persist():
            raise IngestionCancelled("Sync cancelled before atomic persistence.")
        if resolved_commit is None and source_config is None:
            self._repository.synchronize_source(source_id, document_chunks)
        else:
            self._repository.synchronize_source(
                source_id, document_chunks, resolved_commit=resolved_commit, source_config=source_config,
                preflight_id=preflight_id, manifest_digest=manifest_digest,
            )
        documents_indexed = sum(bool(chunks) for _, chunks in document_chunks)
        return IngestionReport(
            documents_discovered=len(document_chunks),
            documents_ingested=documents_indexed,
            chunks_indexed=chunk_count,
            documents_skipped=len(document_chunks) - documents_indexed,
            documents_failed=0,
        )

    def _embed_chunks(
        self,
        chunks: list[Chunk],
        *,
        should_cancel: Callable[[], bool] | None = None,
    ) -> None:
        for batch in _batches(chunks, self._embedding_batch_size):
            if should_cancel and should_cancel():
                raise IngestionCancelled("Sync cancelled while preparing embeddings.")
            embeddings = self._embedder.embed([chunk.content for chunk in batch])
            if len(embeddings) != len(batch):
                raise EmbeddingResponseError(
                    "Embedding provider returned an unexpected number of vectors."
                )
            for chunk, embedding in zip(batch, embeddings, strict=True):
                chunk.embedding = embedding


def _batches(items: list[Chunk], size: int) -> Iterable[list[Chunk]]:
    iterator = iter(items)
    while batch := list(islice(iterator, size)):
        yield batch
