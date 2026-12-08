import pytest

from app.ingestion.pipeline import IngestionCancelled, IngestionPipeline
from app.schemas.document import Document


class FakeEmbedder:
    def embed(self, texts: list[str]) -> list[list[float]]:
        return [[float(index), 1.0] for index, _ in enumerate(texts)]


class FakeRepository:
    def __init__(self) -> None:
        self.chunks_by_path: dict[str, list[object]] = {}
        self.manifest_paths: list[str] = []

    def synchronize_source(
        self, source_id: str, documents: list[tuple[Document, list[object]]]
    ) -> None:
        assert all(document.source_id == source_id for document, _ in documents)
        self.chunks_by_path = {
            document.path: chunks for document, chunks in documents
        }
        self.manifest_paths = [document.path for document, _ in documents]


def _document(path: str, content: str = "# Example\n\nUse a dependency.") -> Document:
    return Document(source_id="fastapi", path=path, content=content)


def test_pipeline_chunks_embeds_and_persists_a_document() -> None:
    repository = FakeRepository()
    pipeline = IngestionPipeline(repository, FakeEmbedder())  # type: ignore[arg-type]
    document = _document("docs/example.md")

    report = pipeline.ingest_documents([document])

    assert report.documents_ingested == 1
    assert report.documents_discovered == 1
    assert report.chunks_indexed == 1
    assert report.documents_skipped == 0
    assert report.documents_failed == 0
    chunks = repository.chunks_by_path["docs/example.md"]
    assert chunks[0].embedding == [0.0, 1.0]  # type: ignore[index,union-attr]
    assert repository.manifest_paths == ["docs/example.md"]


def test_reingestion_removes_a_deleted_file() -> None:
    repository = FakeRepository()
    pipeline = IngestionPipeline(repository, FakeEmbedder())  # type: ignore[arg-type]
    pipeline.ingest_documents([_document("docs/kept.md"), _document("docs/deleted.md")])

    pipeline.ingest_documents([_document("docs/kept.md")])

    assert set(repository.chunks_by_path) == {"docs/kept.md"}
    assert repository.manifest_paths == ["docs/kept.md"]


def test_reingestion_replaces_a_renamed_file() -> None:
    repository = FakeRepository()
    pipeline = IngestionPipeline(repository, FakeEmbedder())  # type: ignore[arg-type]
    pipeline.ingest_documents([_document("docs/before.md")])

    pipeline.ingest_documents([_document("docs/after.md")])

    assert set(repository.chunks_by_path) == {"docs/after.md"}
    assert repository.manifest_paths == ["docs/after.md"]


def test_empty_snapshot_removes_every_document_when_source_id_is_explicit() -> None:
    repository = FakeRepository()
    pipeline = IngestionPipeline(repository, FakeEmbedder())  # type: ignore[arg-type]
    pipeline.ingest_documents([_document("docs/deleted.md")])

    report = pipeline.ingest_documents([], source_id="fastapi")

    assert report.documents_ingested == 0
    assert report.documents_discovered == 0
    assert report.chunks_indexed == 0
    assert report.documents_skipped == 0
    assert report.documents_failed == 0
    assert repository.chunks_by_path == {}
    assert repository.manifest_paths == []


def test_cancellation_stops_embedding_before_another_document() -> None:
    repository = FakeRepository()
    pipeline = IngestionPipeline(repository, FakeEmbedder())  # type: ignore[arg-type]
    cancellation_checks = iter([False, False, True])

    with pytest.raises(IngestionCancelled, match="preparing embeddings"):
        pipeline.ingest_documents(
            [_document("docs/first.md"), _document("docs/second.md")],
            before_persist=lambda: next(cancellation_checks),
        )

    assert repository.manifest_paths == []
