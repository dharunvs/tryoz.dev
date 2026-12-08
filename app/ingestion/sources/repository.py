"""Safe, deterministic inventory and loading of Git repository sources."""

from __future__ import annotations

from dataclasses import dataclass
import fnmatch
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import tempfile
from urllib.parse import unquote, urlparse

from app.schemas.document import Document, DocumentMetadata
from app.schemas.source import Source, SourceType


DEFAULT_MAX_LOCAL_REPOSITORY_BYTES = 1 * 1024 * 1024 * 1024
# Blobs at or below this size are fetched up front with the shallow clone.
FETCH_BLOB_LIMIT = "1m"
GIT_TIMEOUT_SECONDS = 45
GIT_FETCH_TIMEOUT_SECONDS = 300


class RepositorySourceError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class RepositoryInventoryEntry:
    """One tree entry at the resolved commit, never a working-tree path."""

    path: str
    extension: str
    size: int | None
    blob_sha: str
    entry_type: str
    symlink_status: str


@dataclass(frozen=True, slots=True)
class RepositoryMetadata:
    mkdocs_configs: tuple[str, ...] = ()
    docusaurus_configs: tuple[str, ...] = ()
    docusaurus_sidebars: tuple[str, ...] = ()
    sphinx_configs: tuple[str, ...] = ()
    vitepress_configs: tuple[str, ...] = ()
    llms_txt_paths: tuple[str, ...] = ()
    skill_paths: tuple[str, ...] = ()
    root_readme_paths: tuple[str, ...] = ()
    gitattributes_paths: tuple[str, ...] = ()
    submodule_paths: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class RepositoryInventory:
    """A repeatable inventory for exactly one immutable repository revision."""

    repository_url: str
    requested_ref: str
    resolved_commit: str
    entries: tuple[RepositoryInventoryEntry, ...]
    metadata: RepositoryMetadata = RepositoryMetadata()


def preview_repository_source(source: Source) -> tuple[str, int]:
    """Resolve and inventory a repository without reading documents or embedding."""
    report = preflight_repository_source(source)
    return report.inventory.resolved_commit, report.selected_file_count


def preflight_repository_source(
    source: Source,
    *,
    limits: "PreflightLimits | None" = None,
    include_standard_files: bool = False,
    deduplicate_content: bool = True,
    excluded_file_patterns: tuple[str, ...] | None = None,
    excluded_directories: frozenset[str] | None = None,
) -> "RepositoryPreflightReport":
    """Build the reviewed selection manifest before any document body is read.

    Framework configuration blobs are the sole exception: Phase 2 needs those
    small declared configuration files to find canonical documentation roots.
    """
    from app.ingestion.sources.documentation import detect_documentation
    from app.ingestion.sources.preflight import build_preflight_report

    inventory = inventory_repository(source)
    repo_dir = Path(tempfile.mkdtemp(prefix="tryoz_preflight_")) / "repo"
    try:
        _clone_resolved_commit(str(source.url), inventory.resolved_commit, repo_dir)
        documentation = detect_documentation(
            inventory,
            source,
            read_config=lambda path: _read_blob(repo_dir, inventory.resolved_commit, path),
        )
    finally:
        shutil.rmtree(repo_dir.parent, ignore_errors=True)
    options: dict[str, object] = {}
    if excluded_file_patterns is not None:
        options["excluded_file_patterns"] = excluded_file_patterns
    if excluded_directories is not None:
        options["excluded_directories"] = excluded_directories
    return build_preflight_report(
        inventory, source, documentation, limits=limits,
        include_standard_files=include_standard_files,
        deduplicate_content=deduplicate_content, **options,
    )


def inventory_repository(
    source: Source,
    *,
    max_local_repository_bytes: int = DEFAULT_MAX_LOCAL_REPOSITORY_BYTES,
) -> RepositoryInventory:
    """Create a tracked-file inventory for a resolved commit.

    Git read-tree populates the index from the immutable commit and git ls-files
    enumerates it. Ignored and untracked files therefore cannot influence it.
    """
    _validate_repository_source(source)
    if max_local_repository_bytes < 1:
        raise ValueError("max_local_repository_bytes must be positive")

    repo_url = str(source.url)
    _ensure_local_repository_is_within_limit(repo_url, max_local_repository_bytes)
    requested_ref = source.branch or source.version or "HEAD"
    resolved_commit = _resolve_revision(repo_url, requested_ref)
    if source.version and source.branch and resolved_commit != source.version.lower():
        raise RepositorySourceError(
            "Checked out commit does not match the requested fixed revision."
        )

    temp_dir = Path(tempfile.mkdtemp(prefix="tryoz_inventory_"))
    try:
        repo_dir = temp_dir / "repo"
        _clone_resolved_commit(repo_url, resolved_commit, repo_dir)
        entries = _inventory_commit(repo_dir, resolved_commit)
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)

    entries = tuple(sorted(entries, key=lambda item: item.path))
    return RepositoryInventory(repo_url, requested_ref, resolved_commit, entries, _repository_metadata(entries))


def load_repository_source(
    source: Source, *, preflight: "RepositoryPreflightReport | None" = None
) -> list[Document]:
    """Load only the approved entries from a preflight manifest."""
    from app.ingestion.sources.preflight import PreflightLimitExceeded

    _validate_repository_source(source)
    report = preflight or preflight_repository_source(source)
    if not report.approved:
        raise PreflightLimitExceeded(report)
    inventory = report.inventory
    selected_entries = report.selected_entries
    repo_url = str(source.url)
    repository = _extract_repository_name(repo_url)
    branch = source.branch or inventory.requested_ref

    # The inventory establishes every path and blob ID. Fetch content only for
    # selected regular files, from the resolved commit.
    temp_dir = Path(tempfile.mkdtemp(prefix="tryoz_repo_"))
    try:
        repo_dir = temp_dir / "repo"
        _clone_resolved_commit(repo_url, inventory.resolved_commit, repo_dir)
        documents: list[Document] = []
        actual_entries = {entry.path: entry for entry in _inventory_commit(repo_dir, inventory.resolved_commit)}
        for entry in selected_entries:
            if actual_entries.get(entry.path) != entry:
                raise RepositorySourceError("Repository content no longer matches the approved manifest.")
            if entry.entry_type not in {"file", "executable"}:
                raise RepositorySourceError("Approved manifest contains an unsafe Git entry.")
            content = _read_blob(repo_dir, inventory.resolved_commit, entry.path)
            document_url = f"{repo_url.rstrip('/')}/blob/{inventory.resolved_commit}/{entry.path}"
            documents.append(
                Document(
                    source_id=source.id or source.name,
                    path=entry.path,
                    url=document_url,
                    title=None,
                    content=content,
                    metadata=DocumentMetadata(
                        repository=repository,
                        branch=branch,
                        commit_sha=inventory.resolved_commit,
                        library=source.name,
                        version=source.version,
                        language="en",
                        framework=source.name,
                    ),
                )
            )
        return documents
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def _validate_repository_source(source: Source) -> None:
    if source.type != SourceType.REPO_URL:
        raise RepositorySourceError(f"Expected repo_url source, got: {source.type}")


def _resolve_revision(repo_url: str, requested_ref: str) -> str:
    """Resolve branch, tag, HEAD, or full commit before making a clone."""
    # Upload-pack does not advertise arbitrary commit IDs. A full SHA is already
    # immutable; the following fetch verifies that the server makes it available.
    if re.fullmatch(r"[0-9a-fA-F]{40}", requested_ref):
        return requested_ref.lower()
    try:
        result = _run_git(["ls-remote", repo_url, requested_ref, f"{requested_ref}^{{}}"])
    except RepositorySourceError as exc:
        raise RepositorySourceError("Failed to clone repository.") from exc
    candidates = [line.split()[0] for line in result.stdout.splitlines() if line.strip()]
    if not candidates:
        raise RepositorySourceError("Requested branch, tag, or commit could not be resolved.")
    return candidates[-1].lower()


def _clone_resolved_commit(repo_url: str, commit_sha: str, target_dir: Path) -> None:
    """Size-filtered, shallow fetch of an immutable revision.

    Blobs up to the limit arrive in a single pack, so the inventory reads them
    locally. Only larger blobs (images, binaries) are left on the remote and
    fetched on demand; with ``blob:none`` every file needed its own round trip,
    which was slow and failed on large repositories.
    """
    _run_git(["init", "--quiet", str(target_dir)])
    _run_git(["remote", "add", "origin", repo_url], cwd=target_dir)
    _run_git(
        ["fetch", "--quiet", "--depth", "1", f"--filter=blob:limit={FETCH_BLOB_LIMIT}", "origin", commit_sha],
        cwd=target_dir,
        timeout=GIT_FETCH_TIMEOUT_SECONDS,
    )
    _run_git(["read-tree", "FETCH_HEAD"], cwd=target_dir)
    actual = _run_git(["rev-parse", "FETCH_HEAD"], cwd=target_dir).stdout.strip().lower()
    if actual != commit_sha:
        raise RepositorySourceError("Fetched revision differs from the resolved commit.")


def _inventory_commit(repo_dir: Path, commit_sha: str) -> list[RepositoryInventoryEntry]:
    raw_entries = _run_git(["ls-files", "-s", "-z"], cwd=repo_dir).stdout
    entries: list[RepositoryInventoryEntry] = []
    paths: set[str] = set()
    symlink_targets: dict[str, str] = {}
    for raw in raw_entries.split("\0"):
        if not raw:
            continue
        metadata, raw_path = raw.split("\t", 1)
        mode, blob_sha, _stage = metadata.split()
        path = _normalize_relative_path(raw_path)
        if path in paths:
            raise RepositorySourceError("Duplicate path found in repository inventory.")
        paths.add(path)
        if mode == "160000":
            entries.append(RepositoryInventoryEntry(path, "", None, blob_sha, "submodule", "not_symlink"))
        elif mode == "120000":
            target = _read_blob(repo_dir, commit_sha, path)
            symlink_targets[path] = target
            entries.append(
                RepositoryInventoryEntry(path, "", len(target.encode()), blob_sha, "symlink", _symlink_status(path, target))
            )
        elif mode in {"100644", "100755"}:
            size = _blob_size(repo_dir, blob_sha)
            content_prefix = _read_blob(repo_dir, commit_sha, path)[:200] if size <= 1024 else ""
            entry_type = "lfs_pointer" if content_prefix.startswith("version https://git-lfs.github.com/spec/v1") else ("executable" if mode == "100755" else "file")
            entries.append(
                RepositoryInventoryEntry(
                    path, PurePosixPath(path).suffix.lower(), size, blob_sha, entry_type, "not_symlink"
                )
            )
        else:
            raise RepositorySourceError(f"Unsupported Git entry mode for {path!r}: {mode}")
    return _finalize_symlink_statuses(entries, symlink_targets)


def _repository_metadata(entries: tuple[RepositoryInventoryEntry, ...]) -> RepositoryMetadata:
    paths = [entry.path for entry in entries]
    names = lambda predicate: tuple(path for path in paths if predicate(path))
    return RepositoryMetadata(
        mkdocs_configs=names(lambda p: PurePosixPath(p).name in {"mkdocs.yml", "mkdocs.yaml"}),
        docusaurus_configs=names(lambda p: bool(re.fullmatch(r"(?:.*/)?docusaurus\.config\.(?:js|cjs|mjs|ts)", p))),
        docusaurus_sidebars=names(lambda p: bool(re.fullmatch(r"(?:.*/)?sidebars\.(?:js|cjs|mjs|ts|json)", p))),
        sphinx_configs=names(lambda p: PurePosixPath(p).name == "conf.py"),
        vitepress_configs=names(lambda p: ".vitepress/" in p or PurePosixPath(p).name.startswith("vitepress.config.")),
        llms_txt_paths=names(lambda p: PurePosixPath(p).name == "llms.txt"),
        skill_paths=names(lambda p: PurePosixPath(p).name == "SKILL.md"),
        root_readme_paths=tuple(p for p in paths if p == "README.md"),
        gitattributes_paths=tuple(p for p in paths if p == ".gitattributes"),
        submodule_paths=tuple(p for p in paths if next(e for e in entries if e.path == p).entry_type == "submodule"),
    )


def _matching_entries(inventory: RepositoryInventory, source: Source) -> list[RepositoryInventoryEntry]:
    include_globs = source.include_globs or ["**/*.md", "**/*.mdx"]
    return [
        entry
        for entry in inventory.entries
        if entry.entry_type == "file"
        and any(_glob_matches(entry.path, pattern) for pattern in include_globs)
        and not any(_glob_matches(entry.path, pattern) for pattern in source.exclude_globs)
    ]


def _glob_matches(path: str, pattern: str) -> bool:
    normalized = pattern.replace("\\", "/")
    return fnmatch.fnmatchcase(path, normalized) or fnmatch.fnmatchcase(path, normalized.replace("**/", ""))


def _normalize_relative_path(path: str) -> str:
    normalized = path.replace("\\", "/")
    candidate = PurePosixPath(normalized)
    if candidate.is_absolute() or not normalized or any(part in {"", ".", ".."} for part in candidate.parts):
        raise RepositorySourceError("Repository contains an unsafe path.")
    return candidate.as_posix()


def _symlink_status(path: str, target: str) -> str:
    return "safe" if _symlink_destination(path, target) is not None else "escaping"


def _symlink_destination(path: str, target: str) -> str | None:
    if not target or "\x00" in target:
        return None
    target_path = PurePosixPath(target)
    if target_path.is_absolute():
        return None
    resolved_parts = list(PurePosixPath(path).parent.parts)
    for part in target_path.parts:
        if part in {"", "."}:
            continue
        if part == "..":
            if not resolved_parts:
                return None
            resolved_parts.pop()
        else:
            resolved_parts.append(part)
    return PurePosixPath(*resolved_parts).as_posix()


def _finalize_symlink_statuses(
    entries: list[RepositoryInventoryEntry], symlink_targets: dict[str, str]
) -> list[RepositoryInventoryEntry]:
    paths = {entry.path for entry in entries}
    directories = {
        PurePosixPath(entry.path).parent.as_posix()
        for entry in entries
        if PurePosixPath(entry.path).parent.as_posix() != "."
    }
    finalized: list[RepositoryInventoryEntry] = []
    for entry in entries:
        if entry.entry_type != "symlink" or entry.symlink_status != "safe":
            finalized.append(entry)
            continue
        current = entry.path
        seen = {current}
        while current in symlink_targets:
            destination = _symlink_destination(current, symlink_targets[current])
            if destination is None:
                status = "escaping"
                break
            if destination in seen:
                status = "circular"
                break
            seen.add(destination)
            current = destination
        else:
            status = "safe" if current in paths or current in directories else "broken"
        finalized.append(
            RepositoryInventoryEntry(
                entry.path, entry.extension, entry.size, entry.blob_sha, entry.entry_type, status
            )
        )
    return finalized


def _blob_size(repo_dir: Path, blob_sha: str) -> int:
    output = _run_git(["cat-file", "-s", blob_sha], cwd=repo_dir).stdout.strip()
    try:
        return int(output)
    except ValueError as exc:
        raise RepositorySourceError("Could not determine tracked file size.") from exc


def _read_blob(repo_dir: Path, commit_sha: str, path: str) -> str:
    result = _run_git(["show", f"{commit_sha}:{path}"], cwd=repo_dir, text=False)
    return result.stdout.decode("utf-8", errors="replace")


def _ensure_local_repository_is_within_limit(repo_url: str, maximum: int) -> None:
    parsed = urlparse(repo_url)
    if parsed.scheme != "file":
        return
    local_path = Path(unquote(parsed.path))
    if not local_path.exists():
        return
    total = sum(item.stat().st_size for item in local_path.rglob("*") if item.is_file() and not item.is_symlink())
    if total > maximum:
        raise RepositorySourceError("Repository exceeds the configured pre-clone size limit.")


def _run_git(
    args: list[str], *, cwd: Path | None = None, text: bool = True, timeout: int = GIT_TIMEOUT_SECONDS
) -> subprocess.CompletedProcess[str] | subprocess.CompletedProcess[bytes]:
    try:
        return subprocess.run(
            ["git", *args], cwd=cwd, check=True, capture_output=True, text=text, timeout=timeout
        )
    except subprocess.TimeoutExpired as exc:
        raise RepositorySourceError("Repository Git operation timed out.") from exc
    except subprocess.CalledProcessError as exc:
        stderr = exc.stderr.decode(errors="replace") if isinstance(exc.stderr, bytes) else exc.stderr
        raise RepositorySourceError(f"Failed to inspect repository: {stderr.strip()}") from exc


def _extract_repository_name(repo_url: str) -> str:
    parsed = urlparse(repo_url)
    if parsed.scheme == "file":
        return Path(unquote(parsed.path)).name
    value = repo_url.rstrip("/")
    if value.endswith(".git"):
        value = value[:-4]
    parts = value.split("/")
    return "/".join(parts[-2:]) if len(parts) >= 2 else value
