"""Tests for cloning and selecting documentation from Git repositories."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import subprocess

import pytest

from app.ingestion.sources.repository import (
    RepositorySourceError,
    inventory_repository,
    load_repository_source,
)
from app.schemas.source import Source, SourceType


def _git(args: list[str], directory: Path) -> str:
    result = subprocess.run(
        ["git", *args], cwd=directory, check=True, capture_output=True, text=True
    )
    return result.stdout.strip()


@dataclass(frozen=True)
class FixtureRepository:
    path: Path
    main_sha: str
    docs_v2_sha: str


@pytest.fixture
def repository_fixture(tmp_path: Path) -> FixtureRepository:
    """Create two refs with deliberately different documentation snapshots."""
    repository = tmp_path / "docs-repository"
    (repository / "docs" / "nested").mkdir(parents=True)
    (repository / "docs" / "guide.md").write_text("# Main guide", encoding="utf-8")
    (repository / "docs" / "empty.md").touch()
    (repository / "docs" / "skip.md").write_text("# Skip", encoding="utf-8")
    (repository / "docs" / "nested" / "reference.mdx").write_text(
        "# Reference", encoding="utf-8"
    )
    (repository / "README.md").write_text("# Repository readme", encoding="utf-8")
    _git(["init", "--initial-branch", "main"], repository)
    _git(["config", "user.email", "test@example.test"], repository)
    _git(["config", "user.name", "TryOZ Test"], repository)
    _git(["add", "."], repository)
    _git(["commit", "-m", "main documentation"], repository)
    main_sha = _git(["rev-parse", "HEAD"], repository)

    _git(["switch", "-c", "docs-v2"], repository)
    (repository / "docs" / "guide.md").write_text("# V2 guide", encoding="utf-8")
    (repository / "docs" / "feature.md").write_text("# Feature", encoding="utf-8")
    _git(["add", "docs"], repository)
    _git(["commit", "-m", "v2 documentation"], repository)
    docs_v2_sha = _git(["rev-parse", "HEAD"], repository)

    return FixtureRepository(repository, main_sha, docs_v2_sha)


def _source(repository: FixtureRepository, **overrides: object) -> Source:
    values: dict[str, object] = {
        "id": "fixture-docs",
        "name": "fixture-docs",
        "type": SourceType.REPO_URL,
        "url": f"file://{repository.path}",
        "branch": "main",
    }
    values.update(overrides)
    return Source(**values)


def test_repository_source_selects_requested_branch_and_records_metadata(
    repository_fixture: FixtureRepository,
) -> None:
    source = _source(
        repository_fixture,
        branch="docs-v2",
        include_globs=["docs/**/*.md"],
    )

    documents = load_repository_source(source)

    assert [document.path for document in documents] == [
        "docs/empty.md",
        "docs/feature.md",
        "docs/guide.md",
        "docs/skip.md",
    ]
    guide = next(document for document in documents if document.path == "docs/guide.md")
    assert guide.content == "# V2 guide"
    assert str(guide.url) == (
        f"file://{repository_fixture.path}/blob/{repository_fixture.docs_v2_sha}/docs/guide.md"
    )
    assert guide.metadata.branch == "docs-v2"
    assert guide.metadata.commit_sha == repository_fixture.docs_v2_sha
    assert guide.metadata.repository == "docs-repository"


def test_repository_source_applies_include_and_exclude_globs_and_keeps_empty_files(
    repository_fixture: FixtureRepository,
) -> None:
    source = _source(
        repository_fixture,
        include_globs=["docs/**/*.md", "docs/**/*.mdx"],
        exclude_globs=["docs/skip.md", "docs/nested/**/*.mdx"],
    )

    documents = load_repository_source(source)

    assert [document.path for document in documents] == ["docs/empty.md", "docs/guide.md"]
    empty_document = documents[0]
    assert empty_document.content == ""
    assert empty_document.metadata.commit_sha == repository_fixture.main_sha


def test_repository_source_rejects_an_unexpected_fixed_revision(
    repository_fixture: FixtureRepository,
) -> None:
    source = _source(
        repository_fixture,
        include_globs=["docs/**/*.md"],
        version="0" * 40,
    )

    with pytest.raises(RepositorySourceError, match="fixed revision"):
        load_repository_source(source)


def test_repository_source_wraps_clone_failures(repository_fixture: FixtureRepository) -> None:
    source = _source(
        repository_fixture,
        url=f"file://{repository_fixture.path.parent / 'missing-repository'}",
    )

    with pytest.raises(RepositorySourceError, match="Failed to clone repository"):
        load_repository_source(source)


def test_repository_source_rejects_an_incompatible_source_type(
    repository_fixture: FixtureRepository,
) -> None:
    source = Source(
        id="fixture-docs",
        name="fixture-docs",
        type=SourceType.DOCS_URL,
        url=f"file://{repository_fixture.path}",
    )

    with pytest.raises(RepositorySourceError, match="Expected repo_url source"):
        load_repository_source(source)


def test_inventory_is_tracked_only_and_records_stable_blob_metadata(
    repository_fixture: FixtureRepository,
) -> None:
    (repository_fixture.path / "docs" / "untracked.md").write_text("# Not tracked")
    (repository_fixture.path / ".gitignore").write_text("ignored.md\n")
    (repository_fixture.path / "docs" / "ignored.md").write_text("# Ignored")

    inventory = inventory_repository(_source(repository_fixture))
    second_inventory = inventory_repository(_source(repository_fixture))

    assert inventory.resolved_commit == repository_fixture.main_sha
    assert inventory == second_inventory
    assert [entry.path for entry in inventory.entries] == [
        "README.md",
        "docs/empty.md",
        "docs/guide.md",
        "docs/nested/reference.mdx",
        "docs/skip.md",
    ]
    guide = next(entry for entry in inventory.entries if entry.path == "docs/guide.md")
    assert guide.extension == ".md"
    assert guide.size == len("# Main guide")
    assert len(guide.blob_sha) == 40
    assert guide.entry_type == "file"
    assert guide.symlink_status == "not_symlink"


def test_inventory_marks_symlinks_and_submodules_without_following_them(
    repository_fixture: FixtureRepository,
    tmp_path: Path,
) -> None:
    _git(["switch", "main"], repository_fixture.path)
    external = tmp_path / "external"
    external.mkdir()
    _git(["init"], external)
    _git(["config", "user.email", "test@example.test"], external)
    _git(["config", "user.name", "TryOZ Test"], external)
    (external / "README.md").write_text("# Child")
    _git(["add", "."], external)
    _git(["commit", "-m", "child"], external)

    (repository_fixture.path / "docs" / "outside.md").symlink_to("/outside")
    (repository_fixture.path / "docs" / "broken.md").symlink_to("missing.md")
    (repository_fixture.path / "docs" / "loop-a.md").symlink_to("loop-b.md")
    (repository_fixture.path / "docs" / "loop-b.md").symlink_to("loop-a.md")
    _git(["add", "docs"], repository_fixture.path)
    _git(["-c", "protocol.file.allow=always", "submodule", "add", str(external), "vendor/child"], repository_fixture.path)
    _git(["commit", "-m", "add special entries"], repository_fixture.path)

    inventory = inventory_repository(_source(repository_fixture))
    entries = {entry.path: entry for entry in inventory.entries}

    assert entries["docs/outside.md"].entry_type == "symlink"
    assert entries["docs/outside.md"].symlink_status == "escaping"
    assert entries["docs/broken.md"].symlink_status == "broken"
    assert entries["docs/loop-a.md"].symlink_status == "circular"
    assert entries["vendor/child"].entry_type == "submodule"
    assert entries["vendor/child"].size is None
    assert "docs/outside.md" not in [document.path for document in load_repository_source(_source(repository_fixture))]


def test_inventory_rejects_oversized_local_repository_before_clone(
    repository_fixture: FixtureRepository,
) -> None:
    with pytest.raises(RepositorySourceError, match="pre-clone size limit"):
        inventory_repository(_source(repository_fixture), max_local_repository_bytes=1)


def test_inventory_accepts_a_fixed_commit_without_a_branch(
    repository_fixture: FixtureRepository,
) -> None:
    inventory = inventory_repository(
        _source(repository_fixture, branch=None, version=repository_fixture.main_sha)
    )

    assert inventory.requested_ref == repository_fixture.main_sha
    assert inventory.resolved_commit == repository_fixture.main_sha
