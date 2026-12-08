"""Chunk schemas."""

from enum import Enum

from pydantic import BaseModel, Field


class ChunkType(str, Enum):
    PROSE = "prose"
    CODE = "code"


class ChunkMetadata(BaseModel):
    source_id: str
    document_path: str

    library: str | None = None
    version: str | None = None

    heading_path: list[str] = Field(default_factory=list)

    chunk_type: ChunkType

    # Mostly useful for code chunks
    language: str | None = None

    framework: str | None = None
    runtime: list[str] = Field(default_factory=list)

    # Position within the source document
    chunk_index: int


class Chunk(BaseModel):
    id: str | None = None
    document_id: str | None = None

    content: str
    metadata: ChunkMetadata

    token_count: int | None = None
    embedding: list[float] | None = None
