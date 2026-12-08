"""OpenAI-compatible embedding client."""

from collections.abc import Sequence
from math import isfinite
from typing import Protocol

import httpx

from app.config import Settings


class Embedder(Protocol):
    def embed(self, texts: Sequence[str]) -> list[list[float]]: ...


class EmbeddingError(RuntimeError):
    """Base exception for failures while creating embeddings."""


class EmbeddingConfigurationError(EmbeddingError):
    """The embedding provider is not configured correctly."""


class EmbeddingProviderError(EmbeddingError):
    """The embedding provider could not complete a request."""


class EmbeddingResponseError(EmbeddingError):
    """The embedding provider returned an invalid response."""


class LocalEmbedder:
    """In-process ONNX embeddings via fastembed; no network calls after model download.

    Models are cached per name for the life of the process because loading one
    takes seconds and holds a few hundred megabytes of memory.
    """

    _models: dict[str, object] = {}

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def _model(self):  # type: ignore[no-untyped-def]
        name = self._settings.embedding_model
        model = self._models.get(name)
        if model is None:
            try:
                from fastembed import TextEmbedding
            except ImportError as error:
                raise EmbeddingConfigurationError(
                    "EMBEDDING_PROVIDER=local requires the 'fastembed' package."
                ) from error
            try:
                model = TextEmbedding(model_name=name)
            except Exception as error:  # fastembed raises plain ValueError/OSError
                raise EmbeddingConfigurationError(
                    f"Could not load local embedding model '{name}'."
                ) from error
            self._models[name] = model
        return model

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []
        return self._validate(list(self._model().embed(list(texts))), len(texts))

    def embed_query(self, text: str) -> list[float]:
        return self._validate(list(self._model().query_embed(text)), 1)[0]

    def _validate(self, vectors: list[object], expected_count: int) -> list[list[float]]:
        embeddings = [[float(value) for value in vector] for vector in vectors]  # type: ignore[attr-defined]
        if len(embeddings) != expected_count or any(
            len(embedding) != self._settings.embedding_dimensions for embedding in embeddings
        ):
            raise EmbeddingResponseError(
                "Local embedding model output does not match EMBEDDING_DIMENSIONS."
            )
        return embeddings


def build_embedder(settings: Settings) -> Embedder:
    """Return the embedding provider selected by EMBEDDING_PROVIDER."""
    if settings.embedding_provider == "local":
        return LocalEmbedder(settings)
    return OpenAIEmbedder(settings)


def embed_query(embedder: Embedder, text: str) -> list[float]:
    """Embed a search query, using a provider's query-specific path when it has one."""
    query_embed = getattr(embedder, "embed_query", None)
    if callable(query_embed):
        return query_embed(text)
    embeddings = embedder.embed([text])
    if len(embeddings) != 1:
        raise EmbeddingResponseError(
            "Embedding provider returned an unexpected number of vectors."
        )
    return embeddings[0]


class OpenAIEmbedder:
    """Small synchronous client for OpenAI-compatible embeddings endpoints."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []
        if not self._settings.openai_api_key:
            raise EmbeddingConfigurationError(
                "OPENAI_API_KEY is required to create embeddings."
            )

        try:
            response = httpx.post(
                f"{self._settings.openai_base_url}/embeddings",
                headers={"Authorization": f"Bearer {self._settings.openai_api_key}"},
                json={
                    "model": self._settings.embedding_model,
                    "input": list(texts),
                    "dimensions": self._settings.embedding_dimensions,
                },
                timeout=30.0,
            )
            response.raise_for_status()
        except httpx.TimeoutException as error:
            raise EmbeddingProviderError("Embedding provider request timed out.") from error
        except httpx.HTTPStatusError as error:
            raise EmbeddingProviderError("Embedding provider rejected the request.") from error
        except httpx.RequestError as error:
            raise EmbeddingProviderError("Embedding provider request failed.") from error

        return self._parse_embeddings(response, expected_count=len(texts))

    def _parse_embeddings(self, response: httpx.Response, expected_count: int) -> list[list[float]]:
        try:
            data = response.json()["data"]
            if not isinstance(data, list) or len(data) != expected_count:
                raise ValueError("Unexpected number of embeddings.")
            indexed_embeddings = {
                item["index"]: item["embedding"]
                for item in data
                if isinstance(item, dict)
            }
            if set(indexed_embeddings) != set(range(expected_count)):
                raise ValueError("Embedding indexes are incomplete.")
            embeddings = [indexed_embeddings[index] for index in range(expected_count)]
            if any(
                not isinstance(embedding, list)
                or len(embedding) != self._settings.embedding_dimensions
                or any(
                    isinstance(value, bool)
                    or not isinstance(value, (int, float))
                    or not isfinite(value)
                    for value in embedding
                )
                for embedding in embeddings
            ):
                raise ValueError("Invalid embedding vector.")
        except (KeyError, TypeError, ValueError) as error:
            raise EmbeddingResponseError(
                "Embedding provider returned an invalid response."
            ) from error

        return [[float(value) for value in embedding] for embedding in embeddings]
