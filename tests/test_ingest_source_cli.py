from scripts import ingest_source

from app.db.errors import PersistenceWriteError


def test_ingest_cli_reports_persistence_failure_and_returns_nonzero(
    monkeypatch, capsys
) -> None:  # type: ignore[no-untyped-def]
    class FakeSession:
        def __enter__(self) -> object:
            return object()

        def __exit__(self, *_args: object) -> None:
            return None

    class FailingPipeline:
        def __init__(self, **_kwargs: object) -> None:
            pass

        def ingest_repository(self, _source: object) -> object:
            raise PersistenceWriteError("Database source synchronization failed.")

    monkeypatch.setattr(ingest_source, "SessionLocal", FakeSession)
    monkeypatch.setattr(ingest_source, "IngestionPipeline", FailingPipeline)
    monkeypatch.setattr(ingest_source, "OpenAIEmbedder", lambda _settings: object())
    monkeypatch.setattr(ingest_source, "get_settings", lambda: object())

    exit_code = ingest_source.main([
        "https://github.com/fastapi/fastapi",
        "--name",
        "fastapi",
    ])

    assert exit_code == 1
    assert capsys.readouterr().err == (
        "Ingestion persistence failed: Database source synchronization failed.\n"
    )
