"""Deterministic repository-file selection performed before document reads.

The resulting report is deliberately also the loading manifest: callers must
pass it to loading rather than recalculate selection after an operator has
reviewed it.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import PurePosixPath
import re

from app.ingestion.sources.documentation import DocumentationSelection
from app.ingestion.sources.repository import RepositoryInventory, RepositoryInventoryEntry, _glob_matches
from app.schemas.source import Source


DOCUMENT_EXTENSIONS = frozenset({".md", ".mdx", ".rst"})
DEFAULT_EXCLUDED_FILE_PATTERNS = (
    "CHANGELOG*", "LICENSE*", "CODE_OF_CONDUCT*", "CONTRIBUTING*", "SECURITY*", "NEWS*", "AUTHORS*",
)
DEFAULT_EXCLUDED_DIRECTORIES = frozenset({
    ".git", ".github", "node_modules", "vendor", "dist", "build", "coverage",
    "archive", "archived", "deprecated", "legacy", "old",
})
ESTIMATED_CHUNK_BYTES = 3_000
DEFAULT_EMBEDDING_BATCH_SIZE = 64
SAMPLE_PATH_LIMIT = 10
_LOCALE_COMPONENT = re.compile(r"^[a-z]{2,3}(?:[-_][A-Za-z]{2,4})?$", re.I)
_SEMVER_COMPONENT = re.compile(r"^v?\d+(?:\.\d+){1,3}(?:[-+][0-9A-Za-z.-]+)?$")


@dataclass(frozen=True, slots=True)
class PreflightLimits:
    max_file_bytes: int = 2 * 1024 * 1024
    max_selected_files: int = 1_000
    max_total_bytes: int = 25 * 1024 * 1024
    max_estimated_chunks: int = 10_000
    max_estimated_embedding_requests: int = 200
    embedding_batch_size: int = DEFAULT_EMBEDDING_BATCH_SIZE


@dataclass(frozen=True, slots=True)
class FileSelectionDecision:
    path: str
    selected: bool
    reason_code: str
    detail: str
    size: int | None


@dataclass(frozen=True, slots=True)
class RepositoryPreflightReport:
    inventory: RepositoryInventory
    documentation: tuple[DocumentationSelection, ...]
    decisions: tuple[FileSelectionDecision, ...]
    selected_entries: tuple[RepositoryInventoryEntry, ...]
    selected_file_count: int
    rejected_file_count: int
    total_bytes: int
    estimated_chunks: int
    estimated_embedding_requests: int
    warnings: tuple[str, ...]
    limit_violations: tuple[str, ...]
    limits: PreflightLimits

    @property
    def approved(self) -> bool:
        return not self.limit_violations

    @property
    def selected_roots(self) -> tuple[str, ...]:
        return tuple(root for unit in self.documentation for root in unit.roots)

    @property
    def languages(self) -> tuple[str, ...]:
        return tuple(sorted({unit.language for unit in self.documentation if unit.language}))

    @property
    def versions(self) -> tuple[str, ...]:
        return tuple(sorted({unit.version for unit in self.documentation if unit.version}))

    @property
    def sample_selected_paths(self) -> tuple[str, ...]:
        return tuple(item.path for item in self.decisions if item.selected)[:SAMPLE_PATH_LIMIT]

    @property
    def sample_excluded_paths(self) -> tuple[str, ...]:
        return tuple(item.path for item in self.decisions if not item.selected)[:SAMPLE_PATH_LIMIT]


class PreflightLimitExceeded(RuntimeError):
    """The selection is intact but needs explicit operator review."""

    def __init__(self, report: RepositoryPreflightReport) -> None:
        self.report = report
        super().__init__("Repository preflight requires review: " + "; ".join(report.limit_violations))


def build_preflight_report(
    inventory: RepositoryInventory,
    source: Source,
    documentation: tuple[DocumentationSelection, ...],
    *,
    limits: PreflightLimits | None = None,
    include_standard_files: bool = False,
    deduplicate_content: bool = True,
    excluded_file_patterns: tuple[str, ...] = DEFAULT_EXCLUDED_FILE_PATTERNS,
    excluded_directories: frozenset[str] = DEFAULT_EXCLUDED_DIRECTORIES,
) -> RepositoryPreflightReport:
    """Select files without reading their bodies, with one reason per entry."""
    limits = limits or PreflightLimits()
    if limits.embedding_batch_size < 1:
        raise ValueError("embedding_batch_size must be positive")
    roots = tuple(root for unit in documentation for root in unit.roots)
    selected: list[RepositoryInventoryEntry] = []
    decisions: list[FileSelectionDecision] = []
    seen_blobs: set[str] = set()
    explicit_include = bool(source.include_globs)

    for entry in sorted(inventory.entries, key=lambda item: item.path):
        reason, detail = _selection_reason(
            entry, source, roots, documentation, explicit_include, include_standard_files,
            excluded_file_patterns, excluded_directories,
        )
        if reason == "selected" and deduplicate_content and entry.blob_sha in seen_blobs:
            reason, detail = "duplicate_content", "same Git blob as an earlier selected path"
        if reason == "selected":
            selected.append(entry)
            seen_blobs.add(entry.blob_sha)
        decisions.append(FileSelectionDecision(entry.path, reason == "selected", reason, detail, entry.size))

    total_bytes = sum(entry.size or 0 for entry in selected)
    chunks = sum(max(1, ((entry.size or 0) + ESTIMATED_CHUNK_BYTES - 1) // ESTIMATED_CHUNK_BYTES) for entry in selected)
    requests = (chunks + limits.embedding_batch_size - 1) // limits.embedding_batch_size
    violations: list[str] = []
    oversized = [entry.path for entry in selected if (entry.size or 0) > limits.max_file_bytes]
    if oversized:
        violations.append(f"{len(oversized)} selected file(s) exceed max_file_bytes={limits.max_file_bytes}")
    if len(selected) > limits.max_selected_files:
        violations.append(f"selected_file_count={len(selected)} exceeds max_selected_files={limits.max_selected_files}")
    if total_bytes > limits.max_total_bytes:
        violations.append(f"total_bytes={total_bytes} exceeds max_total_bytes={limits.max_total_bytes}")
    if chunks > limits.max_estimated_chunks:
        violations.append(f"estimated_chunks={chunks} exceeds max_estimated_chunks={limits.max_estimated_chunks}")
    if requests > limits.max_estimated_embedding_requests:
        violations.append(f"estimated_embedding_requests={requests} exceeds max_estimated_embedding_requests={limits.max_estimated_embedding_requests}")
    warnings = list(violation for violation in violations)
    if not selected:
        warnings.append("No files were selected.")
    return RepositoryPreflightReport(inventory, documentation, tuple(decisions), tuple(selected), len(selected), len(decisions) - len(selected), total_bytes, chunks, requests, tuple(warnings), tuple(violations), limits)


def _selection_reason(
    entry: RepositoryInventoryEntry, source: Source, roots: tuple[str, ...],
    documentation: tuple[DocumentationSelection, ...], explicit_include: bool,
    include_standard_files: bool, excluded_file_patterns: tuple[str, ...],
    excluded_directories: frozenset[str],
) -> tuple[str, str]:
    # User exclusions are absolute, including for explicit user inclusions.
    if any(_glob_matches(entry.path, pattern) for pattern in source.exclude_globs):
        return "user_excluded", "matched a user exclusion glob"
    if entry.entry_type not in {"file", "executable"}:
        return "unsafe_entry", f"Git entry type is {entry.entry_type}"
    if entry.extension not in DOCUMENT_EXTENSIONS:
        return "non_document_extension", f"{entry.extension or 'no'} extension is not documentation"
    if explicit_include and not any(_glob_matches(entry.path, pattern) for pattern in source.include_globs):
        return "outside_user_include", "did not match a user include glob"
    if not explicit_include and not _under_documentation_root(entry.path, roots):
        return "outside_documentation_root", "not under the detected documentation roots"
    parts = PurePosixPath(entry.path).parts
    selected_languages = set() if explicit_include else {unit.language for unit in documentation if unit.language}
    if selected_languages:
        other_locales = [part for part in parts[:-1] if _LOCALE_COMPONENT.fullmatch(part) and part not in selected_languages and part not in {"archive", "archived", "deprecated", "legacy", "old"}]
        if other_locales:
            return "nonselected_language", f"{other_locales[0]} is not a selected documentation language"
    selected_versions = set() if explicit_include else {unit.version for unit in documentation if unit.version and unit.version != "unversioned"}
    version_components = {"archive", "archived", "deprecated", "legacy", "old"}
    if selected_versions and any((_SEMVER_COMPONENT.fullmatch(part) or part in version_components) and part not in selected_versions for part in parts[:-1]):
        return "nonselected_version", "path belongs to a nonselected documentation version"
    if any(part.casefold() in excluded_directories for part in parts[:-1]):
        return "excluded_directory", "path is in a standard generated or archived directory"
    if not include_standard_files and not explicit_include and any(_glob_matches(PurePosixPath(entry.path).name, pattern) for pattern in excluded_file_patterns):
        return "standard_non_document", "matched a configurable standard exclusion"
    filename = PurePosixPath(entry.path).name.casefold()
    if ".min." in filename or filename.endswith((".generated.md", ".generated.mdx", ".generated.rst")):
        return "generated_content", "filename indicates generated content"
    return "selected", "matches the reviewed documentation selection"


def _under_documentation_root(path: str, roots: tuple[str, ...]) -> bool:
    for root in roots:
        if root == path or path.startswith(f"{root}/"):
            return True
    return False
