import httpx

from app.config import Settings
from app.ingestion.embedder import (
    EmbeddingConfigurationError,
    EmbeddingProviderError,
    EmbeddingResponseError,
    OpenAIEmbedder,
)


def make_settings(api_key: str | None = "test-key") -> Settings:
    return Settings(
        database_url="postgresql+psycopg://tryoz:tryoz@localhost:5432/tryoz",
        openai_api_key=api_key,
        openai_base_url="https://embedding.example/v1",
        embedding_model="test-model",
        embedding_dimensions=2,
    )


def test_embedder_rejects_missing_api_key() -> None:
    try:
        OpenAIEmbedder(make_settings(api_key=None)).embed(["hello"])
    except EmbeddingConfigurationError as error:
        assert str(error) == "OPENAI_API_KEY is required to create embeddings."
    else:
        raise AssertionError("A missing API key should be rejected")


def test_embedder_maps_provider_failures(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    request = httpx.Request("POST", "https://embedding.example/v1/embeddings")

    def fail_request(*_args: object, **_kwargs: object) -> httpx.Response:
        raise httpx.ReadTimeout("Timed out", request=request)

    monkeypatch.setattr("app.ingestion.embedder.httpx.post", fail_request)

    try:
        OpenAIEmbedder(make_settings()).embed(["hello"])
    except EmbeddingProviderError as error:
        assert str(error) == "Embedding provider request timed out."
    else:
        raise AssertionError("A timeout should be translated to an embedding error")


def test_embedder_validates_and_orders_provider_response(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    def successful_response(*_args: object, **_kwargs: object) -> httpx.Response:
        return httpx.Response(
            200,
            request=httpx.Request("POST", "https://embedding.example/v1/embeddings"),
            json={
                "data": [
                    {"index": 1, "embedding": [3, 4]},
                    {"index": 0, "embedding": [1, 2]},
                ]
            },
        )

    monkeypatch.setattr("app.ingestion.embedder.httpx.post", successful_response)

    assert OpenAIEmbedder(make_settings()).embed(["first", "second"]) == [
        [1.0, 2.0],
        [3.0, 4.0],
    ]


def test_embedder_rejects_malformed_provider_response(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    def malformed_response(*_args: object, **_kwargs: object) -> httpx.Response:
        return httpx.Response(
            200,
            request=httpx.Request("POST", "https://embedding.example/v1/embeddings"),
            json={"data": [{"index": 0, "embedding": [1]}]},
        )

    monkeypatch.setattr("app.ingestion.embedder.httpx.post", malformed_response)

    try:
        OpenAIEmbedder(make_settings()).embed(["hello"])
    except EmbeddingResponseError as error:
        assert str(error) == "Embedding provider returned an invalid response."
    else:
        raise AssertionError("Malformed responses should be rejected")
