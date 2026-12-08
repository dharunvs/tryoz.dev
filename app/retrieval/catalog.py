"""Resolve (library, version) requests to indexed source snapshots.

Each indexed version of a library is its own source: ``name`` is the library
(for example ``fastapi``) and ``branch`` is the Git ref that was indexed (for
example ``0.115.0``). A request may name a version by that ref or by the full
commit SHA recorded in the sync manifest; without a version the newest indexed
release is used.
"""

from dataclasses import dataclass
from datetime import datetime
import re

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import ChunkRecord, SourceRecord, SourceSyncManifest


@dataclass(frozen=True, slots=True)
class IndexedVersion:
    library: str
    version: str
    source_id: str
    commit: str | None
    chunk_count: int
    synced_at: datetime | None


class LibraryNotFoundError(LookupError):
    """No indexed source exists for the requested library."""


class VersionNotFoundError(LookupError):
    """The library is indexed, but not at the requested version."""

    def __init__(self, library: str, version: str, available: list[str]) -> None:
        super().__init__(
            f"{library} {version} is not indexed. Available versions: {', '.join(available)}."
        )
        self.available = available


def _version_key(version: str) -> tuple[int, tuple[object, ...]]:
    """Sort release-looking refs numerically ahead of branch names."""
    numbers = re.findall(r"\d+", version)
    if numbers and re.fullmatch(r"v?\d+(\.\d+)*([.-]?[a-z]+\d*)?", version, re.IGNORECASE):
        return (1, tuple(int(number) for number in numbers))
    return (0, (version,))


def list_indexed_versions(session: Session) -> list[IndexedVersion]:
    """Every source that has completed a sync, newest version first per library."""
    counts = (
        select(ChunkRecord.source_id, func.count().label("chunk_count"))
        .group_by(ChunkRecord.source_id)
        .subquery()
    )
    rows = session.execute(
        select(SourceRecord, SourceSyncManifest, counts.c.chunk_count)
        .join(SourceSyncManifest, SourceSyncManifest.source_id == SourceRecord.id)
        .join(counts, counts.c.source_id == SourceRecord.id)
    ).all()
    versions = [
        IndexedVersion(
            library=source.name,
            version=source.branch or (manifest.resolved_commit or source.version or "")[:12] or source.id,
            source_id=source.id,
            commit=manifest.resolved_commit or source.version,
            chunk_count=int(chunk_count),
            synced_at=manifest.synced_at,
        )
        for source, manifest, chunk_count in rows
    ]
    return sorted(versions, key=lambda item: (item.library, _negate(_version_key(item.version))))


def _negate(key: tuple[int, tuple[object, ...]]) -> tuple[object, ...]:
    group, parts = key
    return (-group, tuple(-part if isinstance(part, int) else part for part in parts))


def resolve_version(session: Session, library: str, version: str | None = None) -> IndexedVersion:
    """Find the indexed snapshot for a library, defaulting to its newest version."""
    wanted = library.strip().lower()
    candidates = [item for item in list_indexed_versions(session) if item.library.lower() == wanted]
    if not candidates:
        raise LibraryNotFoundError(f"No indexed documentation for '{library}'.")
    if not version:
        return candidates[0]
    requested = version.strip().lower().removeprefix("v")
    for item in candidates:
        if item.version.lower().removeprefix("v") == requested:
            return item
        if item.commit and len(requested) >= 7 and item.commit.lower().startswith(requested):
            return item
    raise VersionNotFoundError(library, version, [item.version for item in candidates])
