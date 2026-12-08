import pytest
from pydantic import ValidationError

from app.schemas.source import Source, SourceType


def _repository_source(**overrides: object) -> Source:
    values: dict[str, object] = {
        "name": "fastapi",
        "type": SourceType.REPO_URL,
        "url": "https://github.com/fastapi/fastapi",
    }
    values.update(overrides)
    return Source(**values)


@pytest.mark.parametrize(
    "overrides",
    [
        {"url": "not a URL"},
        {"url": "ftp://example.test/docs"},
        {"id": "   "},
        {"name": "\t"},
        {"branch": " "},
        {"version": "v0.115.0"},
        {"include_globs": ["/docs/**/*.md"]},
        {"exclude_globs": ["../secrets/*.md"]},
    ],
)
def test_repository_source_rejects_invalid_contract_values(overrides: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        _repository_source(**overrides)


def test_repository_source_accepts_a_pinned_commit_and_relative_globs() -> None:
    source = _repository_source(
        id=" fastapi-docs ",
        branch=" 0.115.0 ",
        version="40e33e492dbf4af6172997f4e3238a32e56cbe26",
        include_globs=["docs/en/docs/**/*.md", "docs/en/docs/**/*.mdx"],
        exclude_globs=["docs/en/docs/release-notes.md"],
    )

    assert source.id == "fastapi-docs"
    assert source.branch == "0.115.0"


def test_non_repository_sources_reject_repository_specific_options() -> None:
    with pytest.raises(ValidationError, match="only supported for repo_url"):
        Source(
            name="website",
            type=SourceType.DOCS_URL,
            url="https://fastapi.tiangolo.com",
            include_globs=["docs/**/*.md"],
        )
