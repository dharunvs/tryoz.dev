"""Dense documentation search API."""

from typing import Annotated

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
    OpenAIEmbedder,
)
from app.retrieval.service import RetrievalService
from app.schemas.search import SearchResponse

router = APIRouter(prefix="/search", tags=["search"])
SessionDependency = Annotated[Session, Depends(get_session)]


def get_embedder() -> Embedder:
    """Build the configured embedding provider for a request.

    Keeping this as a FastAPI dependency makes the API independently testable
    with a deterministic provider while production continues to use OpenAI.
    """
    try:
        return OpenAIEmbedder(get_settings())
    except SettingsError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error


@router.get("", response_model=SearchResponse)
def search(
    query: Annotated[str, Query(min_length=1, max_length=2_000)],
    session: SessionDependency,
    embedder: Annotated[Embedder, Depends(get_embedder)],
    limit: Annotated[int, Query(ge=1, le=20)] = 5,
    source_id: Annotated[str | None, Query(max_length=255)] = None,
    version: Annotated[str | None, Query(max_length=40)] = None,
) -> SearchResponse:
    """Find documentation chunks closest in embedding space to the query."""
    try:
        if source_id:
            source = session.get(SourceRecord, source_id)
            if source is None:
                raise HTTPException(status_code=404, detail="The selected source no longer exists.")
            # The active index is a single source snapshot. A requested revision
            # is a guard against searching a different snapshot than intended.
            manifest = session.get(SourceSyncManifest, source_id)
            if version and (manifest is None or version != manifest.resolved_commit):
                raise HTTPException(status_code=404, detail="That revision is not the active indexed snapshot.")
        service = RetrievalService(embedder, ChunkRepository(session))
        return service.search(query, limit, source_id)
    except SettingsError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except EmbeddingConfigurationError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except EmbeddingError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error
    except PersistenceError as error:
        raise HTTPException(
            status_code=503, detail="Search is temporarily unavailable."
        ) from error
