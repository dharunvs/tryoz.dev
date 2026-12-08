from collections.abc import Generator

from fastapi.testclient import TestClient

from app.api import search as search_api
from app.config import SettingsError
from app.db.errors import PersistenceQueryError
from app.main import app
from app.ingestion.embedder import (
    EmbeddingConfigurationError,
    EmbeddingProviderError,
    EmbeddingResponseError,
)
from app.schemas.search import SearchResult


def make_result(identifier: str) -> SearchResult:
    return SearchResult(
        id=identifier,
        content=f"content for {identifier}",
        source_id="fastapi",
        document_path=f"docs/{identifier}.md",
        source_url=f"https://example.test/{identifier}",
        heading_path=["Dependencies"],
        score=0.0,
    )


def test_search_endpoint_fuses_dense_and_lexical_candidates(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    class FakeEmbedder:
        def __init__(self, _settings: object) -> None:
            pass

        def embed(self, texts: list[str]) -> list[list[float]]:
            assert texts == ["dependency injection"]
            return [[0.25, 0.75]]

    class FakeRepository:
        dense_limits: list[int] = []
        text_limits: list[int] = []

        def __init__(self, _session: object) -> None:
            pass

        def search_by_embedding(
            self, embedding: list[float], limit: int
        ) -> list[SearchResult]:
            assert embedding == [0.25, 0.75]
            self.dense_limits.append(limit)
            return [make_result("dense-only"), make_result("both")]

        def search_by_text(self, query: str, limit: int) -> list[SearchResult]:
            assert query == "dependency injection"
            self.text_limits.append(limit)
            return [make_result("both"), make_result("text-only")]

    def fake_session() -> Generator[object, None, None]:
        yield object()

    monkeypatch.setattr(search_api, "OpenAIEmbedder", FakeEmbedder)
    monkeypatch.setattr(search_api, "ChunkRepository", FakeRepository)
    app.dependency_overrides[search_api.get_session] = fake_session
    try:
        response = TestClient(app).get(
            "/search", params={"query": "  dependency injection  ", "limit": 3}
        )
    finally:
        app.dependency_overrides.pop(search_api.get_session, None)

    assert response.status_code == 200
    body = response.json()
    assert body["query"] == "dependency injection"
    assert [result["id"] for result in body["results"]] == [
        "both",
        "dense-only",
        "text-only",
    ]
    assert FakeRepository.dense_limits == [50]
    assert FakeRepository.text_limits == [50]


def test_search_endpoint_maps_embedding_errors_to_safe_http_responses(
    monkeypatch,
) -> None:  # type: ignore[no-untyped-def]
    class FailingEmbedder:
        error: Exception

        def __init__(self, _settings: object) -> None:
            pass

        def embed(self, _texts: list[str]) -> list[list[float]]:
            raise self.error

    class FakeRepository:
        def __init__(self, _session: object) -> None:
            pass

    def fake_session() -> Generator[object, None, None]:
        yield object()

    monkeypatch.setattr(search_api, "OpenAIEmbedder", FailingEmbedder)
    monkeypatch.setattr(search_api, "ChunkRepository", FakeRepository)
    app.dependency_overrides[search_api.get_session] = fake_session
    try:
        for error, status_code in (
            (EmbeddingConfigurationError("Embedding is not configured."), 503),
            (EmbeddingProviderError("Embedding provider request timed out."), 502),
            (EmbeddingResponseError("Embedding provider returned an invalid response."), 502),
        ):
            FailingEmbedder.error = error
            response = TestClient(app).get("/search", params={"query": "dependencies"})
            assert response.status_code == status_code
            assert response.json() == {"detail": str(error)}
    finally:
        app.dependency_overrides.pop(search_api.get_session, None)


def test_search_endpoint_maps_invalid_settings_to_service_unavailable(
    monkeypatch,
) -> None:  # type: ignore[no-untyped-def]
    def invalid_settings() -> object:
        raise SettingsError("EMBEDDING_DIMENSIONS must be positive.")

    def fake_session() -> Generator[object, None, None]:
        yield object()

    monkeypatch.setattr(search_api, "get_settings", invalid_settings)
    app.dependency_overrides[search_api.get_session] = fake_session
    try:
        response = TestClient(app).get("/search", params={"query": "dependencies"})
    finally:
        app.dependency_overrides.pop(search_api.get_session, None)

    assert response.status_code == 503
    assert response.json() == {"detail": "EMBEDDING_DIMENSIONS must be positive."}


def test_search_endpoint_hides_database_query_failures(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    class FakeEmbedder:
        def __init__(self, _settings: object) -> None:
            pass

        def embed(self, _texts: list[str]) -> list[list[float]]:
            return [[0.25, 0.75]]

    class FailingRepository:
        def __init__(self, _session: object) -> None:
            pass

        def search_by_embedding(self, _embedding: list[float], _limit: int) -> list[SearchResult]:
            raise PersistenceQueryError("connection to database failed")

        def search_by_text(self, _query: str, _limit: int) -> list[SearchResult]:
            raise AssertionError("Search stops after the first persistence failure")

    def fake_session() -> Generator[object, None, None]:
        yield object()

    monkeypatch.setattr(search_api, "OpenAIEmbedder", FakeEmbedder)
    monkeypatch.setattr(search_api, "ChunkRepository", FailingRepository)
    app.dependency_overrides[search_api.get_session] = fake_session
    try:
        response = TestClient(app).get("/search", params={"query": "dependencies"})
    finally:
        app.dependency_overrides.pop(search_api.get_session, None)

    assert response.status_code == 503
    assert response.json() == {"detail": "Search is temporarily unavailable."}
