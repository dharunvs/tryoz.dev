"""Rank fusion utilities."""

from collections.abc import Sequence

from app.schemas.search import SearchResult

RRF_K = 60


def reciprocal_rank_fusion(
    ranked_lists: Sequence[Sequence[SearchResult]],
    limit: int,
    k: int = RRF_K,
) -> list[SearchResult]:
    """Merge ranked lists without assuming their scores share a scale."""
    if limit < 1:
        return []
    if k < 0:
        raise ValueError("RRF k must not be negative.")

    scores: dict[str, float] = {}
    results_by_id: dict[str, SearchResult] = {}
    for ranked_results in ranked_lists:
        for rank, result in enumerate(ranked_results, start=1):
            results_by_id.setdefault(result.id, result)
            scores[result.id] = scores.get(result.id, 0.0) + 1.0 / (k + rank)

    ranked_ids = sorted(scores, key=lambda result_id: (-scores[result_id], result_id))
    return [
        results_by_id[result_id].model_copy(update={"score": scores[result_id]})
        for result_id in ranked_ids[:limit]
    ]
