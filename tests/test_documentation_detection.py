"""Phase 2 deterministic documentation-system detection tests."""

from app.ingestion.sources.documentation import detect_documentation
from app.ingestion.sources.repository import RepositoryInventory, RepositoryInventoryEntry
from app.schemas.source import Source, SourceType


def _inventory(*paths: str) -> RepositoryInventory:
    return RepositoryInventory("file:///repo", "main", "a" * 40, tuple(RepositoryInventoryEntry(path, path[path.rfind("."):].lower() if "." in path else "", 1, "b" * 40, "file", "not_symlink") for path in paths))


def test_mkdocs_custom_english_root_uses_config_without_reading_documents() -> None:
    inventory = _inventory("mkdocs.yml", "docs/en/docs/index.md", "docs/fr/docs/index.md", "docs/ja/docs/index.md")
    selection = detect_documentation(inventory, read_config=lambda path: "docs_dir: docs/en/docs\n" if path == "mkdocs.yml" else None)[0]
    assert selection.documentation_system == "mkdocs"
    assert selection.roots == ("docs/en/docs",)
    assert selection.language == "en"
    assert selection.resolved_commit == "a" * 40


def test_explicit_globs_override_framework_detection() -> None:
    inventory = _inventory("mkdocs.yml", "docs/index.md", "handbook/guide.md")
    source = Source(name="repo", type=SourceType.REPO_URL, url="file:///repo", include_globs=["handbook/**/*.md"])
    selection = detect_documentation(inventory, source)[0]
    assert selection.strategy == "explicit_patterns"
    assert selection.roots == ("handbook",)


def test_generic_docs_and_root_readme_fallbacks_are_deterministic() -> None:
    docs = detect_documentation(_inventory("docs/a.md", "src/go/main.go"))[0]
    readme = detect_documentation(_inventory("README.md", "src/main.py"))[0]
    assert (docs.strategy, docs.roots, docs.version) == ("conventional_directory", ("docs",), "unversioned")
    assert (readme.strategy, readme.roots) == ("root_readme", ("README.md",))


def test_docusaurus_configured_docs_path_and_vitepress_root() -> None:
    docusaurus = _inventory("website/docusaurus.config.js", "website/content/intro.mdx")
    selected = detect_documentation(docusaurus, read_config=lambda _: "path: 'content'")[0]
    vitepress = detect_documentation(_inventory("guide/.vitepress/config.ts", "guide/index.md"))[0]
    assert selected.roots == ("website/content",)
    assert vitepress.documentation_system == "vitepress"
    assert vitepress.roots == ("guide",)


def test_two_letter_source_directory_is_not_a_locale() -> None:
    selection = detect_documentation(_inventory("docs/go/tutorial.md"))[0]
    assert selection.language is None


def test_current_version_tree_beats_semver_siblings_but_only_tree_is_kept() -> None:
    current = detect_documentation(_inventory("docs/current/intro.md", "docs/v1.0/intro.md"))[0]
    archived_only = detect_documentation(_inventory("docs/legacy/intro.md"))[0]
    assert (current.roots, current.version) == (("docs/current",), "current")
    assert archived_only.roots == ("docs",)
