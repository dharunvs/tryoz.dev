"""Source schemas."""

from enum import Enum
import re

from pydantic import AnyUrl, BaseModel, Field, field_validator, model_validator


class SourceType(str, Enum):
    REPO_URL = "repo_url"
    DOCS_URL = "docs_url"
    LLMS_TXT = "llms_txt"


class Source(BaseModel):
    id: str | None = None
    name: str
    type: SourceType
    # Git supports local file URLs as well as HTTP(S); accepting both lets the
    # ingestion path be verified against a real local fixture repository.
    url: AnyUrl

    # Optional source-level metadata
    branch: str | None = None
    version: str | None = None

    include_globs: list[str] = Field(default_factory=list)
    exclude_globs: list[str] = Field(default_factory=list)

    @field_validator("url")
    @classmethod
    def validate_repository_url_scheme(cls, value: AnyUrl) -> AnyUrl:
        if value.scheme not in {"https", "http", "file"}:
            raise ValueError("must use an http(s) or file URL")
        return value

    @field_validator("id", "name", "branch", "version", mode="before")
    @classmethod
    def validate_nonblank_identifiers(cls, value: str | None) -> str | None:
        if value is None:
            return None
        if not isinstance(value, str) or not value.strip():
            raise ValueError("must be a non-blank string")
        return value.strip()

    @field_validator("version")
    @classmethod
    def validate_version_is_commit_sha(cls, value: str | None) -> str | None:
        if value is not None and not re.fullmatch(r"[0-9a-f]{40}", value, re.IGNORECASE):
            raise ValueError("must be a full 40-character Git commit SHA")
        return value

    @field_validator("include_globs", "exclude_globs")
    @classmethod
    def validate_globs_are_relative(cls, values: list[str]) -> list[str]:
        for value in values:
            if not value.strip():
                raise ValueError("glob patterns must not be blank")
            path_parts = value.replace("\\", "/").split("/")
            if value.startswith("/") or ".." in path_parts:
                raise ValueError("glob patterns must be relative to the repository root")
        return values

    @model_validator(mode="after")
    def validate_repository_options(self) -> "Source":
        if self.type != SourceType.REPO_URL and (
            self.branch or self.version or self.include_globs or self.exclude_globs
        ):
            raise ValueError("branch, version, and globs are only supported for repo_url sources")
        return self
