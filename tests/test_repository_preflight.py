"""Phase 3 selection manifests are complete before content loading starts."""

from app.ingestion.sources.documentation import detect_documentation
from app.ingestion.sources.preflight import PreflightLimits, build_preflight_report
from app.ingestion.sources.repository import RepositoryInventory, RepositoryInventoryEntry
from app.schemas.source import Source, SourceType


def _source(**kwargs: object) -> Source:
    values: dict[str, object] = {"name": "repo", "type": SourceType.REPO_URL, "url": "file:///repo"}
    values.update(kwargs)
    return Source(**values)


def _inventory(entries: list[tuple[str, int, str]]) -> RepositoryInventory:
    return RepositoryInventory(
        "file:///repo", "main", "a" * 40,
        tuple(RepositoryInventoryEntry(path, path[path.rfind("."):], size, blob, "file", "not_symlink") for path, size, blob in entries),
    )


def test_preflight_has_a_reason_for_every_path_and_filters_language_defaults() -> None:
    inventory = _inventory([
        ("docs/en/guide.md", 20, "1" * 40),
        ("docs/fr/guide.md", 20, "2" * 40),
        ("docs/CHANGELOG.md", 20, "3" * 40),
        ("docs/legacy/old.md", 20, "4" * 40),
        ("src/main.py", 20, "5" * 40),
    ])
    report = build_preflight_report(inventory, _source(), detect_documentation(inventory))

    assert [entry.path for entry in report.selected_entries] == ["docs/en/guide.md"]
    assert report.selected_file_count + report.rejected_file_count == len(inventory.entries)
    assert {item.path: item.reason_code for item in report.decisions} == {
        "docs/CHANGELOG.md": "standard_non_document",
        "docs/en/guide.md": "selected",
        "docs/fr/guide.md": "nonselected_language",
        "docs/legacy/old.md": "excluded_directory",
        "src/main.py": "non_document_extension",
    }


def test_preflight_stops_selection_that_exceeds_limits_without_truncating() -> None:
    inventory = _inventory([(f"docs/{number}.md", 10, f"{number:040x}") for number in range(3)])
    report = build_preflight_report(
        inventory, _source(), detect_documentation(inventory),
        limits=PreflightLimits(max_selected_files=2),
    )

    assert not report.approved
    assert report.selected_file_count == 3
    assert "max_selected_files" in report.limit_violations[0]


def test_user_include_can_explicitly_select_a_standard_file() -> None:
    inventory = _inventory([("CHANGELOG.md", 10, "1" * 40)])
    report = build_preflight_report(
        inventory, _source(include_globs=["CHANGELOG.md"]), detect_documentation(inventory, _source(include_globs=["CHANGELOG.md"])),
    )

    assert report.decisions[0].selected
