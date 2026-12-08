"""Search request and response schemas."""

from datetime import datetime

from pydantic import BaseModel, Field


class SearchResult(BaseModel):
    id: str
    content: str
    source_id: str
    document_path: str
    source_url: str | None
    heading_path: list[str]
    score: float = Field(
        description="Relevance score; higher is better. Reranker logit when reranked, otherwise the RRF or single-retriever score."
    )


class SearchResponse(BaseModel):
    query: str
    results: list[SearchResult]
    library: str | None = None
    version: str | None = None
    mode: str = "hybrid"
    reranked: bool = False


class LibraryVersion(BaseModel):
    version: str
    source_id: str
    commit: str | None
    chunk_count: int
    synced_at: datetime | None


class Library(BaseModel):
    library: str
    versions: list[LibraryVersion]
