from datetime import datetime, timezone

import pytest

from app.retrieval import catalog
from app.retrieval.catalog import IndexedVersion, VersionNotFoundError, resolve_version
from app.retrieval.service import RetrievalService
from app.schemas.search import SearchResult


def _version(version: str, commit: str = "a" * 40) -> IndexedVersion:
    return IndexedVersion("fastapi", version, f"fastapi@{version}", commit, 10, datetime.now(timezone.utc))


def _result(chunk_id: str, content: str = "text") -> SearchResult:
    return SearchResult(
        id=chunk_id,
        content=content,
        source_id="fastapi@0.115.0",
        document_path=f"{chunk_id}.md",
        source_url=None,
        heading_path=[],
        score=0.0,
    )


@pytest.fixture
def indexed(monkeypatch):  # type: ignore[no-untyped-def]
    versions = [_version("0.95.0", "d666ccb6" + "0" * 32), _version("0.165.2"), _version("0.115.0")]
    monkeypatch.setattr(
        catalog,
        "list_indexed_versions",
        lambda _session: sorted(versions, key=lambda v: catalog._negate(catalog._version_key(v.version))),
    )
    return versions


def test_newest_release_is_the_default(indexed) -> None:  # type: ignore[no-untyped-def]
    assert resolve_version(None, "FastAPI").version == "0.165.2"  # type: ignore[arg-type]


def test_versions_resolve_by_ref_with_or_without_v_prefix(indexed) -> None:  # type: ignore[no-untyped-def]
    assert resolve_version(None, "fastapi", "v0.115.0").source_id == "fastapi@0.115.0"  # type: ignore[arg-type]


def test_versions_resolve_by_commit_prefix(indexed) -> None:  # type: ignore[no-untyped-def]
    assert resolve_version(None, "fastapi", "d666ccb6").version == "0.95.0"  # type: ignore[arg-type]


def test_unknown_version_lists_what_is_available(indexed) -> None:  # type: ignore[no-untyped-def]
    with pytest.raises(VersionNotFoundError) as error:
        resolve_version(None, "fastapi", "0.1.0")  # type: ignore[arg-type]
    assert error.value.available == ["0.165.2", "0.115.0", "0.95.0"]


def test_unknown_library_is_reported(indexed) -> None:  # type: ignore[no-untyped-def]
    with pytest.raises(catalog.LibraryNotFoundError):
        resolve_version(None, "django")  # type: ignore[arg-type]


class _Embedder:
    def embed(self, texts: list[str]) -> list[list[float]]:
        return [[1.0, 0.0] for _ in texts]


class _Repository:
    def __init__(self) -> None:
        self.dense = [_result(f"d{i}") for i in range(40)]
        self.lexical = [_result(f"l{i}") for i in range(40)]

    def search_by_embedding(self, _embedding: list[float], limit: int, source_id: str | None = None) -> list[SearchResult]:
        return self.dense[:limit]

    def search_by_text(self, _query: str, limit: int, source_id: str | None = None) -> list[SearchResult]:
        return self.lexical[:limit]


class _ReverseReranker:
    def __init__(self) -> None:
        self.seen = 0

    def rerank(self, _query: str, results: list[SearchResult], limit: int) -> list[SearchResult]:
        self.seen = len(results)
        return list(reversed(results))[:limit]


def test_reranker_reads_a_wider_candidate_pool_then_trims() -> None:
    reranker = _ReverseReranker()
    service = RetrievalService(_Embedder(), _Repository(), reranker)  # type: ignore[arg-type]

    response = service.search("question", limit=3)

    assert reranker.seen == 20
    assert len(response.results) == 3


def test_rerank_can_be_disabled_per_request() -> None:
    reranker = _ReverseReranker()
    service = RetrievalService(_Embedder(), _Repository(), reranker)  # type: ignore[arg-type]

    service.search("question", limit=3, rerank=False)

    assert reranker.seen == 0


def test_single_retriever_modes_skip_fusion() -> None:
    service = RetrievalService(_Embedder(), _Repository())  # type: ignore[arg-type]

    assert [r.id for r in service.search("q", 2, mode="dense").results] == ["d0", "d1"]
    assert [r.id for r in service.search("q", 2, mode="lexical").results] == ["l0", "l1"]
