"""Ingest a Markdown documentation repository into pgvector."""

from __future__ import annotations

import argparse
import sys

from app.config import get_settings
from app.db.repository import ChunkRepository
from app.db.errors import PersistenceWriteError
from app.db.models import SourceRecord
from app.db.session import SessionLocal
from app.ingestion.embedder import build_embedder
from app.ingestion.pipeline import IngestionPipeline
from app.schemas.source import Source, SourceType


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="Git repository URL")
    parser.add_argument("--name", required=True, help="Stable source name, e.g. fastapi")
    parser.add_argument("--id", help="Optional stable source ID; defaults to --name")
    parser.add_argument("--branch", default="master")
    parser.add_argument(
        "--expected-commit",
        dest="expected_commit",
        help="Require the checked-out repository commit to match this full SHA",
    )
    parser.add_argument(
        "--include-glob",
        action="append",
        dest="include_globs",
        help="Repeat to include only matching files; defaults to Markdown and MDX files",
    )
    parser.add_argument(
        "--exclude-glob", action="append", default=[], dest="exclude_globs"
    )
    args = parser.parse_args(argv)

    source = Source(
        id=args.id or args.name,
        name=args.name,
        type=SourceType.REPO_URL,
        url=args.url,
        branch=args.branch,
        version=args.expected_commit,
        include_globs=args.include_globs or [],
        exclude_globs=args.exclude_globs,
    )
    try:
        with SessionLocal() as session:
            pipeline = IngestionPipeline(
                repository=ChunkRepository(session),
                embedder=build_embedder(get_settings()),
            )
            report = pipeline.ingest_repository(source)
            register_source(session, source)
    except PersistenceWriteError as error:
        print(f"Ingestion persistence failed: {error}", file=sys.stderr)
        return 1
    print(
        "Ingestion succeeded: "
        f"discovered={report.documents_discovered}, "
        f"indexed_documents={report.documents_ingested}, "
        f"indexed_chunks={report.chunks_indexed}, "
        f"skipped={report.documents_skipped}, "
        f"failed={report.documents_failed}."
    )
    return 0


def register_source(session, source: Source) -> None:  # type: ignore[no-untyped-def]
    """Save the source so the catalog, API and UI can list it."""
    session.merge(
        SourceRecord(
            id=source.id,
            name=source.name,
            type=source.type.value,
            url=str(source.url),
            branch=source.branch,
            version=source.version,
            include_globs=source.include_globs,
            exclude_globs=source.exclude_globs,
            selection_policy={},
        )
    )
    session.commit()


if __name__ == "__main__":
    raise SystemExit(main())
