"""Search request and response schemas."""

from pydantic import BaseModel, Field


class SearchResult(BaseModel):
    id: str
    content: str
    source_id: str
    document_path: str
    source_url: str | None
    heading_path: list[str]
    score: float = Field(description="Hybrid reciprocal-rank-fusion score; higher is more relevant.")


class SearchResponse(BaseModel):
    query: str
    results: list[SearchResult]
