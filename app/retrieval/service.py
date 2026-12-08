"""Dense retrieval orchestration."""

from app.db.repository import ChunkRepository
from app.ingestion.embedder import EmbeddingResponseError, Embedder
from app.retrieval.fusion import reciprocal_rank_fusion
from app.schemas.search import SearchResponse

CANDIDATE_LIMIT = 50


class RetrievalService:
    """Embed a query then return its closest stored chunks."""

    def __init__(self, embedder: Embedder, repository: ChunkRepository) -> None:
        self._embedder = embedder
        self._repository = repository

    def search(self, query: str, limit: int = 5, source_id: str | None = None) -> SearchResponse:
        normalized_query = query.strip()
        if not normalized_query:
            raise ValueError("Query must not be blank.")
        embeddings = self._embedder.embed([normalized_query])
        if len(embeddings) != 1:
            raise EmbeddingResponseError(
                "Embedding provider returned an unexpected number of vectors."
            )
        query_embedding = embeddings[0]
        dense = self._repository.search_by_embedding(query_embedding, CANDIDATE_LIMIT, source_id) if source_id else self._repository.search_by_embedding(query_embedding, CANDIDATE_LIMIT)
        lexical = self._repository.search_by_text(normalized_query, CANDIDATE_LIMIT, source_id) if source_id else self._repository.search_by_text(normalized_query, CANDIDATE_LIMIT)
        return SearchResponse(
            query=normalized_query,
            results=reciprocal_rank_fusion(
                [
                    dense,
                    lexical,
                ],
                limit,
            ),
        )
