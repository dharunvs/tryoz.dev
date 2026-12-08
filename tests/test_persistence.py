from sqlalchemy.exc import SQLAlchemyError

from app.db.errors import PersistenceQueryError, PersistenceWriteError
from app.db.repository import ChunkRepository
from app.schemas.chunk import Chunk, ChunkMetadata, ChunkType
from app.schemas.document import Document


def test_repository_wraps_database_query_failures() -> None:
    class FailingQuerySession:
        def execute(self, _statement: object) -> object:
            raise SQLAlchemyError("connection refused")

    repository = ChunkRepository(FailingQuerySession())  # type: ignore[arg-type]

    try:
        repository.search_by_text("dependencies", limit=5)
    except PersistenceQueryError as error:
        assert str(error) == "Database text search failed."
        assert isinstance(error.__cause__, SQLAlchemyError)
    else:
        raise AssertionError("Database query errors must be translated")


def test_repository_rolls_back_and_wraps_commit_failures() -> None:
    class FailingCommitSession:
        rollback_calls = 0

        def execute(self, _statement: object) -> None:
            return None

        def add_all(self, _records: object) -> None:
            return None

        def get(self, _model: object, _source_id: str) -> None:
            return None

        def add(self, _record: object) -> None:
            return None

        def commit(self) -> None:
            raise SQLAlchemyError("commit failed")

        def rollback(self) -> None:
            self.rollback_calls += 1

    session = FailingCommitSession()
    repository = ChunkRepository(session)  # type: ignore[arg-type]
    document = Document(source_id="fastapi", path="docs/example.md", content="# Example")
    chunk = Chunk(
        content="Example content",
        metadata=ChunkMetadata(
            source_id="fastapi",
            document_path=document.path,
            chunk_type=ChunkType.PROSE,
            chunk_index=0,
        ),
        embedding=[0.1, 0.2, 0.3],
    )

    try:
        repository.synchronize_source("fastapi", [(document, [chunk])])
    except PersistenceWriteError as error:
        assert str(error) == "Database source synchronization failed."
        assert isinstance(error.__cause__, SQLAlchemyError)
    else:
        raise AssertionError("Commit failures must be translated")

    assert session.rollback_calls == 1
