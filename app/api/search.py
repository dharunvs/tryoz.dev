"""Hybrid, version-aware documentation search API."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.config import SettingsError, get_settings
from app.db.errors import PersistenceError
from app.db.models import SourceRecord, SourceSyncManifest
from app.db.repository import ChunkRepository
from app.db.session import get_session
from app.ingestion.embedder import (
    EmbeddingConfigurationError,
    EmbeddingError,
    Embedder,
    LocalEmbedder,
    OpenAIEmbedder,
)
from app.retrieval.catalog import (
    LibraryNotFoundError,
    VersionNotFoundError,
    list_indexed_versions,
    resolve_version,
)
from app.retrieval.reranker import CrossEncoderReranker, Reranker, RerankerError
from app.retrieval.service import RetrievalService
from app.schemas.search import Library, LibraryVersion, SearchResponse

router = APIRouter(prefix="/search", tags=["search"])
libraries_router = APIRouter(prefix="/libraries", tags=["search"])
SessionDependency = Annotated[Session, Depends(get_session)]


def get_embedder() -> Embedder:
    """Build the configured embedding provider for a request.

    Keeping this as a FastAPI dependency makes the API independently testable
    with a deterministic provider.
    """
    try:
        settings = get_settings()
    except SettingsError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    if settings.embedding_provider == "local":
        return LocalEmbedder(settings)
    return OpenAIEmbedder(settings)


def get_reranker() -> Reranker | None:
    try:
        settings = get_settings()
    except SettingsError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    return CrossEncoderReranker(settings.reranker_model) if settings.reranker_enabled else None


@router.get("", response_model=SearchResponse)
def search(
    query: Annotated[str, Query(min_length=1, max_length=2_000)],
    session: SessionDependency,
    embedder: Annotated[Embedder, Depends(get_embedder)],
    reranker: Annotated[Reranker | None, Depends(get_reranker)],
    limit: Annotated[int, Query(ge=1, le=20)] = 5,
    source_id: Annotated[str | None, Query(max_length=255)] = None,
    library: Annotated[str | None, Query(max_length=255, description="Library name, e.g. fastapi")] = None,
    version: Annotated[
        str | None,
        Query(max_length=64, description="Indexed ref (e.g. 0.115.0) or commit SHA. Defaults to the newest indexed version when a library is given."),
    ] = None,
    mode: Annotated[Literal["hybrid", "dense", "lexical"], Query()] = "hybrid",
    rerank: Annotated[bool, Query(description="Apply the cross-encoder when the server has one enabled.")] = True,
) -> SearchResponse:
    """Search indexed documentation, scoped to one library version when requested."""
    try:
        resolved_library: str | None = None
        resolved_version: str | None = None
        if library:
            indexed = resolve_version(session, library, version)
            source_id = indexed.source_id
            resolved_library, resolved_version = indexed.library, indexed.version
        elif source_id:
            source = session.get(SourceRecord, source_id)
            if source is None:
                raise HTTPException(status_code=404, detail="The selected source no longer exists.")
            # A requested revision guards against searching a different snapshot
            # than the caller intended.
            manifest = session.get(SourceSyncManifest, source_id)
            if version and (manifest is None or version != manifest.resolved_commit):
                raise HTTPException(status_code=404, detail="That revision is not the active indexed snapshot.")
        service = RetrievalService(embedder, ChunkRepository(session), reranker)
        response = service.search(query, limit, source_id, mode=mode, rerank=rerank)
        return response.model_copy(
            update={
                "library": resolved_library,
                "version": resolved_version,
                "mode": mode,
                "reranked": rerank and service.reranks,
            }
        )
    except (LibraryNotFoundError, VersionNotFoundError) as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except SettingsError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except EmbeddingConfigurationError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except EmbeddingError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error
    except RerankerError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except PersistenceError as error:
        raise HTTPException(
            status_code=503, detail="Search is temporarily unavailable."
        ) from error


@libraries_router.get("", response_model=list[Library])
def libraries(session: SessionDependency) -> list[Library]:
    """Indexed libraries and the versions available for each."""
    grouped: dict[str, list[LibraryVersion]] = {}
    for item in list_indexed_versions(session):
        grouped.setdefault(item.library, []).append(
            LibraryVersion(
                version=item.version,
                source_id=item.source_id,
                commit=item.commit,
                chunk_count=item.chunk_count,
                synced_at=item.synced_at,
            )
        )
    return [Library(library=name, versions=versions) for name, versions in grouped.items()]
