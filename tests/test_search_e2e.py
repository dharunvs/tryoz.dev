"""End-to-end verification using real PostgreSQL, pgvector, and migrations."""

from collections.abc import Generator
from pathlib import Path
import subprocess

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.api import search as search_api
from app.db.models import SourceSyncManifest
from app.db.repository import ChunkRepository
from app.ingestion.pipeline import IngestionPipeline
from app.main import app
from app.schemas.source import Source, SourceType
from app.ingestion.sources.repository import load_repository_source
from fakes import DeterministicEmbedder


def _git(args: list[str], directory: Path) -> None:
    subprocess.run(["git", *args], cwd=directory, check=True, capture_output=True, text=True)


def _fixture_repository(root: Path) -> Path:
    repository = root / "tiny-docs"
    (repository / "docs").mkdir(parents=True)
    (repository / "docs" / "orbital-kiwi.md").write_text(
        "# Orbital Kiwi Deployment\n\n"
        "The orbital-kiwi service deploys with `kiwi deploy --orbit`.",
        encoding="utf-8",
    )
    _git(["init", "--initial-branch", "main"], repository)
    _git(["config", "user.email", "test@example.test"], repository)
    _git(["config", "user.name", "TryOZ Test"], repository)
    _git(["add", "."], repository)
    _git(["commit", "-m", "fixture docs"], repository)
    return repository


def test_ingested_repository_is_searchable_through_the_api(
    pgvector_database: str, tmp_path: Path
) -> None:
    """Ingest a real local Git repository and retrieve its expected chunk."""
    engine = create_engine(pgvector_database)
    session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    repository_path = _fixture_repository(tmp_path)
    source = Source(
        id="tiny-docs",
        name="tiny-docs",
        type=SourceType.REPO_URL,
        url=f"file://{repository_path}",
        branch="main",
        include_globs=["docs/**/*.md"],
    )
    embedder = DeterministicEmbedder()

    try:
        with session_factory() as session:
            report = IngestionPipeline(ChunkRepository(session), embedder).ingest_repository(source)
        assert report.documents_ingested == 1
        assert report.chunks_indexed == 1

        def get_test_session() -> Generator[Session, None, None]:
            with session_factory() as session:
                yield session

        app.dependency_overrides[search_api.get_session] = get_test_session
        app.dependency_overrides[search_api.get_embedder] = lambda: embedder
        response = TestClient(app).get("/search", params={"query": "orbital-kiwi deploy"})
        assert response.status_code == 200
        assert response.json()["results"][0]["document_path"] == "docs/orbital-kiwi.md"
        assert "kiwi deploy --orbit" in response.json()["results"][0]["content"]
    finally:
        app.dependency_overrides.pop(search_api.get_session, None)
        app.dependency_overrides.pop(search_api.get_embedder, None)
        with engine.begin() as connection:
            connection.execute(text("TRUNCATE TABLE chunks, source_sync_manifests"))
        engine.dispose()


def test_repository_reingestion_removes_deleted_and_renamed_paths(
    pgvector_database: str, tmp_path: Path
) -> None:
    """A later Git snapshot is authoritative for both chunks and its manifest."""
    engine = create_engine(pgvector_database)
    session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    repository_path = _fixture_repository(tmp_path)
    deleted_path = repository_path / "docs" / "deleted.md"
    deleted_path.write_text("# Delete me\n\nThis file will disappear.", encoding="utf-8")
    _git(["add", "."], repository_path)
    _git(["commit", "-m", "add file that will be deleted"], repository_path)
    source = Source(
        id="changing-docs",
        name="changing-docs",
        type=SourceType.REPO_URL,
        url=f"file://{repository_path}",
        branch="main",
        include_globs=["docs/**/*.md"],
    )

    def ingest() -> None:
        with session_factory() as session:
            IngestionPipeline(
                ChunkRepository(session), DeterministicEmbedder()
            ).ingest_repository(source)

    try:
        ingest()

        deleted_path.unlink()
        _git(["add", "--all"], repository_path)
        _git(["commit", "-m", "delete old docs"], repository_path)
        ingest()

        with session_factory() as session:
            paths = session.execute(
                text(
                    "SELECT DISTINCT document_path FROM chunks "
                    "WHERE source_id = 'changing-docs'"
                )
            ).scalars().all()
            manifest = session.get(SourceSyncManifest, "changing-docs")
        assert paths == ["docs/orbital-kiwi.md"]
        assert manifest is not None
        assert manifest.document_paths == ["docs/orbital-kiwi.md"]

        _git(
            ["mv", "docs/orbital-kiwi.md", "docs/renamed-orbital-kiwi.md"],
            repository_path,
        )
        _git(["commit", "-m", "rename docs"], repository_path)
        ingest()

        with session_factory() as session:
            paths = session.execute(
                text(
                    "SELECT DISTINCT document_path FROM chunks "
                    "WHERE source_id = 'changing-docs'"
                )
            ).scalars().all()
            manifest = session.get(SourceSyncManifest, "changing-docs")
        assert paths == ["docs/renamed-orbital-kiwi.md"]
        assert manifest is not None
        assert manifest.document_paths == ["docs/renamed-orbital-kiwi.md"]
    finally:
        with engine.begin() as connection:
            connection.execute(text("TRUNCATE TABLE chunks, source_sync_manifests"))
        engine.dispose()
