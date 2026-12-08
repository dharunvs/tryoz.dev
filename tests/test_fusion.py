from app.retrieval.fusion import reciprocal_rank_fusion
from app.schemas.search import SearchResult


def result(identifier: str) -> SearchResult:
    return SearchResult(
        id=identifier,
        content=identifier,
        source_id="source",
        document_path=f"{identifier}.md",
        source_url=None,
        heading_path=[],
        score=0.0,
    )


def test_rrf_boosts_results_present_in_both_rankings() -> None:
    fused = reciprocal_rank_fusion(
        [[result("dense-only"), result("both")], [result("both"), result("text-only")]],
        limit=3,
    )

    assert [item.id for item in fused] == ["both", "dense-only", "text-only"]
    assert fused[0].score > fused[1].score


def test_rrf_merges_results_and_breaks_ties_by_id() -> None:
    fused = reciprocal_rank_fusion([[result("b")], [result("a")]], limit=2)

    assert [item.id for item in fused] == ["a", "b"]


def test_rrf_handles_an_empty_modality() -> None:
    fused = reciprocal_rank_fusion([[result("dense")], []], limit=5)

    assert [item.id for item in fused] == ["dense"]
