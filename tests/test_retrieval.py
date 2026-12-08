from app.retrieval.service import RetrievalService
from app.ingestion.embedder import EmbeddingResponseError
from app.schemas.search import SearchResult


class FakeEmbedder:
    def embed(self, texts: list[str]) -> list[list[float]]:
        assert texts == ["dependency injection"]
        return [[0.25, 0.75]]


class FakeRepository:
    def search_by_embedding(self, embedding: list[float], limit: int) -> list[SearchResult]:
        assert embedding == [0.25, 0.75]
        assert limit == 50
        return [
            SearchResult(
                id="chunk-1",
                content="Use Depends for dependency injection.",
                source_id="fastapi",
                document_path="docs/dependencies.md",
                source_url="https://example.test/dependencies",
                heading_path=["Dependencies"],
                score=0.91,
            )
        ]

    def search_by_text(self, query: str, limit: int) -> list[SearchResult]:
        assert query == "dependency injection"
        assert limit == 50
        return [
            SearchResult(
                id="chunk-1",
                content="Use Depends for dependency injection.",
                source_id="fastapi",
                document_path="docs/dependencies.md",
                source_url="https://example.test/dependencies",
                heading_path=["Dependencies"],
                score=0.8,
            )
        ]


def test_search_embeds_the_query_and_returns_nearest_chunks() -> None:
    service = RetrievalService(FakeEmbedder(), FakeRepository())  # type: ignore[arg-type]

    response = service.search("  dependency injection  ", limit=3)

    assert response.query == "dependency injection"
    assert response.results[0].document_path == "docs/dependencies.md"


def test_search_rejects_blank_query() -> None:
    service = RetrievalService(FakeEmbedder(), FakeRepository())  # type: ignore[arg-type]

    try:
        service.search("   ")
    except ValueError as error:
        assert str(error) == "Query must not be blank."
    else:
        raise AssertionError("Blank queries should be rejected")


def test_search_returns_dense_results_when_text_search_has_no_matches() -> None:
    class NoTextMatchRepository(FakeRepository):
        def search_by_text(self, query: str, limit: int) -> list[SearchResult]:
            return []

    service = RetrievalService(FakeEmbedder(), NoTextMatchRepository())  # type: ignore[arg-type]

    response = service.search("dependency injection")

    assert [result.id for result in response.results] == ["chunk-1"]


def test_search_rejects_an_empty_embedding_response() -> None:
    class EmptyEmbedder:
        def embed(self, texts: list[str]) -> list[list[float]]:
            assert texts == ["dependency injection"]
            return []

    service = RetrievalService(EmptyEmbedder(), FakeRepository())  # type: ignore[arg-type]

    try:
        service.search("dependency injection")
    except EmbeddingResponseError as error:
        assert str(error) == "Embedding provider returned an unexpected number of vectors."
    else:
        raise AssertionError("Empty embedding responses should be rejected")
