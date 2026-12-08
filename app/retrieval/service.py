"""Hybrid retrieval orchestration: dense + full-text, fused, optionally reranked."""

from typing import Literal

from app.db.repository import ChunkRepository
from app.ingestion.embedder import Embedder, embed_query
from app.retrieval.fusion import reciprocal_rank_fusion
from app.retrieval.reranker import Reranker
from app.schemas.search import SearchResponse, SearchResult

CANDIDATE_LIMIT = 50
# How many fused candidates the cross-encoder reads. Larger is slower but lets
# the reranker rescue relevant chunks that fusion ranked lower.
RERANK_CANDIDATES = 20

SearchMode = Literal["dense", "lexical", "hybrid"]


class RetrievalService:
    """Embed a query, retrieve candidates both ways, fuse them, then rerank."""

    def __init__(
        self,
        embedder: Embedder,
        repository: ChunkRepository,
        reranker: Reranker | None = None,
    ) -> None:
        self._embedder = embedder
        self._repository = repository
        self._reranker = reranker

    @property
    def reranks(self) -> bool:
        return self._reranker is not None

    def search(
        self,
        query: str,
        limit: int = 5,
        source_id: str | None = None,
        mode: SearchMode = "hybrid",
        rerank: bool = True,
    ) -> SearchResponse:
        normalized_query = query.strip()
        if not normalized_query:
            raise ValueError("Query must not be blank.")

        use_reranker = rerank and self._reranker is not None
        candidate_count = max(limit, RERANK_CANDIDATES) if use_reranker else limit

        ranked_lists: list[list[SearchResult]] = []
        if mode in ("dense", "hybrid"):
            query_embedding = embed_query(self._embedder, normalized_query)
            ranked_lists.append(self._dense(query_embedding, source_id))
        if mode in ("lexical", "hybrid"):
            ranked_lists.append(self._lexical(normalized_query, source_id))

        if mode == "hybrid":
            candidates = reciprocal_rank_fusion(ranked_lists, candidate_count)
        else:
            candidates = ranked_lists[0][:candidate_count]

        if use_reranker:
            results = self._reranker.rerank(normalized_query, candidates, limit)  # type: ignore[union-attr]
        else:
            results = candidates[:limit]
        return SearchResponse(query=normalized_query, results=results)

    def _dense(self, embedding: list[float], source_id: str | None) -> list[SearchResult]:
        if source_id:
            return self._repository.search_by_embedding(embedding, CANDIDATE_LIMIT, source_id)
        return self._repository.search_by_embedding(embedding, CANDIDATE_LIMIT)

    def _lexical(self, query: str, source_id: str | None) -> list[SearchResult]:
        if source_id:
            return self._repository.search_by_text(query, CANDIDATE_LIMIT, source_id)
        return self._repository.search_by_text(query, CANDIDATE_LIMIT)
