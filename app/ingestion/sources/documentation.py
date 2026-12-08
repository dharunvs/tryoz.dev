"""Deterministic documentation-root detection for repository inventories.

The detector operates on an immutable :class:`RepositoryInventory`.  A caller
may provide ``read_config`` for the small set of declared configuration files
where contents are needed; document bodies are never read here.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import PurePosixPath
import ast
import re

from app.ingestion.sources.repository import RepositoryInventory
from app.schemas.source import Source


ConfigReader = Callable[[str], str | None]

_DOC_EXTENSIONS = frozenset({".md", ".mdx", ".rst"})
_PREFERRED_LANGUAGES = ("en", "en-US", "en_GB")
_VERSION_NAMES = frozenset({"current", "latest", "stable"})
_OLD_VERSION_NAMES = frozenset({"archive", "archived", "old", "legacy", "deprecated"})
_SEMVER = re.compile(r"^v?\d+(?:\.\d+){1,3}(?:[-+][0-9A-Za-z.-]+)?$")
_LOCALE = re.compile(r"^[a-z]{2,3}(?:[-_][A-Za-z]{2,4})?$", re.I)


@dataclass(frozen=True, slots=True)
class DocumentationSelection:
    """An explainable canonical documentation selection for one repository."""

    strategy: str
    documentation_system: str
    roots: tuple[str, ...]
    language: str | None
    version: str | None
    confidence: str
    evidence: tuple[str, ...]
    resolved_commit: str
    candidate_paths: tuple[str, ...] | None = None
    navigation_paths: tuple[str, ...] = ()
    shared_paths: tuple[str, ...] = ()
    language_source: str | None = None
    version_source: str | None = None
    warnings: tuple[str, ...] = ()


def detect_documentation(
    inventory: RepositoryInventory,
    source: Source | None = None,
    *,
    read_config: ConfigReader | None = None,
) -> tuple[DocumentationSelection, ...]:
    """Return deterministic documentation units without reading document bodies.

    ``read_config`` is called only for discovered framework configuration files.
    It should read the blob from ``inventory.resolved_commit``, not a checkout.
    """
    files = tuple(sorted(entry.path for entry in inventory.entries if entry.entry_type == "file"))
    file_set = frozenset(files)
    if source and (source.include_globs or source.exclude_globs):
        return (_explicit_selection(inventory, source, files),)

    selections: list[DocumentationSelection] = []
    for config in files:
        system = _framework_for(config)
        if system is None:
            continue
        roots, evidence = _framework_roots(system, config, files, file_set, read_config)
        if roots:
            selections.append(_make_selection(inventory, "framework_config", system, roots, evidence, "high", files))

    if selections:
        # A monorepo can expose independent config files.  Do not merge them;
        # exact duplicates are folded into a single stable result.
        unique = {(item.documentation_system, item.roots): item for item in selections}
        return tuple(sorted(unique.values(), key=lambda item: (item.roots, item.documentation_system)))

    roots = _conventional_roots(files)
    if roots:
        return (_make_selection(inventory, "conventional_directory", "generic", roots, (), "medium", files),)
    if "README.md" in file_set:
        return (_make_selection(inventory, "root_readme", "generic", ("README.md",), ("root README found",), "low", files),)
    return (_make_selection(inventory, "none", "none", (), ("no documentation candidates found",), "low", files),)


def _explicit_selection(inventory: RepositoryInventory, source: Source, files: tuple[str, ...]) -> DocumentationSelection:
    from app.ingestion.sources.repository import _glob_matches

    matched = tuple(path for path in files if not source.include_globs or any(_glob_matches(path, glob) for glob in source.include_globs))
    roots = _minimal_roots(matched)
    evidence = ["user-supplied include/exclude patterns take precedence"]
    if source.include_globs:
        evidence.append(f"{len(source.include_globs)} include pattern(s) supplied")
    if source.exclude_globs:
        evidence.append(f"{len(source.exclude_globs)} exclude pattern(s) supplied")
    return _make_selection(inventory, "explicit_patterns", "user_defined", roots, tuple(evidence), "high", files)


def _framework_for(path: str) -> str | None:
    name = PurePosixPath(path).name
    if name in {"mkdocs.yml", "mkdocs.yaml"}:
        return "mkdocs"
    if re.fullmatch(r"docusaurus\.config\.(?:js|cjs|mjs|ts)", name):
        return "docusaurus"
    if name == "conf.py":
        return "sphinx"
    if ".vitepress/" in path or name in {"vitepress.config.ts", "vitepress.config.js", "vitepress.config.mts"}:
        return "vitepress"
    return None


def _framework_roots(system: str, config: str, files: tuple[str, ...], file_set: frozenset[str], read_config: ConfigReader | None) -> tuple[tuple[str, ...], tuple[str, ...]]:
    parent = _parent(config)
    text = read_config(config) if read_config else None
    if system == "mkdocs":
        root = _configured_path(text, "docs_dir", parent) or _join(parent, "docs")
        return _prefer_current_roots(_existing_roots((root,), files), files), (f"{config} found",)
    if system == "docusaurus":
        root = _configured_path(text, "path", parent) or _join(parent, "docs")
        # Docusaurus configs commonly live in website/ while documentation is
        # sibling website/docs; only accept roots actually present in inventory.
        return _prefer_current_roots(_existing_roots((root,), files), files), (f"{config} found",)
    if system == "sphinx":
        roots = _sphinx_roots(config, text, files)
        return roots, (f"{config} found",)
    # .vitepress/config.* belongs within the docs root; a config at the root
    # makes the repository root the docs root.
    root = parent.split("/.vitepress", 1)[0] if "/.vitepress" in parent else parent
    return _prefer_current_roots(_existing_roots((_clean_root(root),), files), files), (f"{config} found",)


def _configured_path(text: str | None, key: str, parent: str) -> str | None:
    if not text:
        return None
    # Covers YAML ``docs_dir: docs/en`` and static JS/TS ``path: 'docs'``.
    match = re.search(rf"(?m)^\s*{re.escape(key)}\s*[:=]\s*['\"]?([^'\"\n,#}}]+)", text)
    if not match:
        return None
    value = match.group(1).strip()
    if not value or any(part == ".." for part in PurePosixPath(value).parts):
        return None
    return _join(parent, value)


def _sphinx_roots(config: str, text: str | None, files: tuple[str, ...]) -> tuple[str, ...]:
    parent = _parent(config)
    configured = _configured_path(text, "source_dir", parent)
    candidates = (configured,) if configured else (parent, _join(parent, "docs"))
    return _existing_roots(tuple(root for root in candidates if root is not None), files)


def _conventional_roots(files: tuple[str, ...]) -> tuple[str, ...]:
    return _prefer_current_roots(_existing_roots(("docs", "documentation", "website/docs", "site/docs"), files), files)


def _make_selection(inventory: RepositoryInventory, strategy: str, system: str, roots: tuple[str, ...], evidence: tuple[str, ...], confidence: str, files: tuple[str, ...]) -> DocumentationSelection:
    language, version, derived = _language_and_version(roots, files)
    language_source = "conventional_locale" if language else None
    version_source = "conventional_version" if version else None
    return DocumentationSelection(strategy, system, roots, language, version, confidence, tuple((*evidence, *derived)), inventory.resolved_commit,
        None, (), (), language_source, version_source, ())


def _language_and_version(roots: tuple[str, ...], files: tuple[str, ...]) -> tuple[str | None, str | None, tuple[str, ...]]:
    evidence: list[str] = []
    languages: set[str] = set()
    versions: set[str] = set()
    for root in roots:
        children = _root_children(root, files)
        locale_children = sorted(child for child in children if _LOCALE.fullmatch(child))
        confirmed = len(locale_children) >= 3
        preferred = next((item for item in _PREFERRED_LANGUAGES if item in locale_children), None)
        if preferred and (confirmed or len(locale_children) > 1):
            languages.add(preferred)
            evidence.append(f"{preferred} locale tree found")
        # A framework can declare a root such as docs/en/docs.  Confirm that
        # the component is a locale by checking sibling locale subtrees with
        # the same remaining suffix, rather than trusting any two-letter name.
        parts = PurePosixPath(root).parts
        for index, component in enumerate(parts):
            if component not in _PREFERRED_LANGUAGES:
                continue
            prefix = "/".join(parts[:index])
            suffix = "/".join(parts[index + 1:])
            siblings = {
                path[len(prefix) + 1:].split("/", 1)[0]
                for path in files
                if (not prefix or path.startswith(f"{prefix}/"))
                and path.count("/") >= len(parts)
                and (not suffix or f"/{suffix}/" in path)
            }
            locale_siblings = {sibling for sibling in siblings if _LOCALE.fullmatch(sibling)}
            if len(locale_siblings) >= 3 or len(locale_siblings) > 1:
                languages.add(component)
                evidence.append(f"{component} locale tree found")
        versions.update(child for child in children if child in _VERSION_NAMES)
        versions.update(child for child in children if _SEMVER.fullmatch(child))
    language = next((item for item in _PREFERRED_LANGUAGES if item in languages), None)
    root_version_parts = {part for root in roots for part in PurePosixPath(root).parts}
    version = next((item for item in ("current", "latest", "stable") if item in versions or item in root_version_parts), None)
    if version is None and not any(_is_version_component(part) for root in roots for part in PurePosixPath(root).parts):
        version = "unversioned" if roots else None
    if version:
        evidence.append(f"{version} documentation selected")
    return language, version, tuple(evidence)


def _root_children(root: str, files: tuple[str, ...]) -> set[str]:
    prefix = f"{root}/" if root else ""
    return {path[len(prefix):].split("/", 1)[0] for path in files if path.startswith(prefix) and "/" in path[len(prefix):]}


def _existing_roots(candidates: tuple[str, ...], files: tuple[str, ...]) -> tuple[str, ...]:
    return tuple(sorted({_clean_root(root) for root in candidates if any(path.startswith(f"{_clean_root(root)}/") and PurePosixPath(path).suffix.lower() in _DOC_EXTENSIONS for path in files)}))


def _prefer_current_roots(roots: tuple[str, ...], files: tuple[str, ...]) -> tuple[str, ...]:
    """Narrow a root to its declared-current child when one is present.

    Archive and semver-only trees deliberately remain selected: excluding the
    only available documentation would contradict the detector's safe fallback.
    """
    selected: list[str] = []
    for root in roots:
        children = _root_children(root, files)
        current = next((name for name in ("current", "latest", "stable") if name in children and _has_docs(_join(root, name), files)), None)
        selected.append(_join(root, current) if current else root)
    return tuple(sorted(set(selected)))


def _has_docs(root: str, files: tuple[str, ...]) -> bool:
    return any(path.startswith(f"{root}/") and PurePosixPath(path).suffix.lower() in _DOC_EXTENSIONS for path in files)


def _minimal_roots(paths: tuple[str, ...]) -> tuple[str, ...]:
    roots = {str(PurePosixPath(path).parent) if "/" in path else path for path in paths}
    return tuple(sorted("" if root == "." else root for root in roots))


def _parent(path: str) -> str:
    parent = PurePosixPath(path).parent.as_posix()
    return "" if parent == "." else parent


def _join(parent: str, child: str) -> str:
    return _clean_root(f"{parent}/{child}" if parent else child)


def _clean_root(root: str) -> str:
    return root.strip("/")


def _is_version_component(part: str) -> bool:
    return part in _VERSION_NAMES or part in _OLD_VERSION_NAMES or bool(_SEMVER.fullmatch(part))
