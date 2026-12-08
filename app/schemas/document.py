"""Document schemas."""

from typing import Literal
from pydantic import BaseModel, Field


class DocumentMetadata(BaseModel):
    repository: str | None = None
    branch: str | None = None
    commit_sha: str | None = None

    library: str | None = None
    version: str | None = None

    language: str | None = None
    framework: str | None = None
    runtime: list[str] = Field(default_factory=list)


class DocumentBlockMetadata(BaseModel):
    level: int | None = None
    language: str | None = None
    admonition_type: str | None = None
    heading_path: list[str] = Field(default_factory=list)


class DocumentBlock(BaseModel):
    type: Literal[
        "heading",
        "paragraph",
        "code",
        "list",
        "admonition",
    ]
    content: str
    metadata: DocumentBlockMetadata = Field(default_factory=DocumentBlockMetadata)


class Document(BaseModel):
    source_id: str
    path: str
    url: str | None = None
    title: str | None = None

    content: str
    blocks: list[DocumentBlock] = Field(default_factory=list)

    metadata: DocumentMetadata = Field(default_factory=DocumentMetadata)
