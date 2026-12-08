"""Immutable, canonical repository selection manifests."""

from __future__ import annotations

from dataclasses import asdict
import hashlib
import json
from typing import Any

from app.ingestion.sources.documentation import DocumentationSelection
from app.ingestion.sources.preflight import FileSelectionDecision, PreflightLimits, RepositoryPreflightReport
from app.ingestion.sources.repository import RepositoryInventory, RepositoryInventoryEntry, RepositoryMetadata
from app.schemas.source import Source


MANIFEST_SCHEMA_VERSION = 1


class ManifestError(ValueError):
    pass


def canonical_json(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def manifest_digest(payload: dict[str, object]) -> str:
    value = dict(payload)
    value.pop("manifest_digest", None)
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def serialize_preflight(report: RepositoryPreflightReport, source: Source, *, options: dict[str, object] | None = None) -> dict[str, object]:
    """Produce the entire durable report.  No document body is represented."""
    payload: dict[str, object] = {
        "schema_version": MANIFEST_SCHEMA_VERSION,
        "source_config": source.model_dump(mode="json"),
        "resolved_commit": report.inventory.resolved_commit,
        "inventory": {"repository_url": report.inventory.repository_url, "requested_ref": report.inventory.requested_ref,
                      "resolved_commit": report.inventory.resolved_commit, "metadata": asdict(report.inventory.metadata),
                      "entries": [asdict(item) for item in report.inventory.entries]},
        "documentation": [asdict(item) for item in report.documentation],
        "decisions": [asdict(item) for item in report.decisions],
        "selected_entries": [asdict(item) for item in report.selected_entries],
        "counts": {"selected_file_count": report.selected_file_count, "rejected_file_count": report.rejected_file_count,
                   "total_bytes": report.total_bytes, "estimated_chunks": report.estimated_chunks,
                   "estimated_embedding_requests": report.estimated_embedding_requests},
        "limits": asdict(report.limits), "warnings": list(report.warnings),
        "limit_violations": list(report.limit_violations), "selection_options": options or {},
        "limit_violation_details": [
            {"code": f"limit_{index + 1}", "message": violation}
            for index, violation in enumerate(report.limit_violations)
        ],
    }
    payload["manifest_digest"] = manifest_digest(payload)
    return payload


def deserialize_preflight(payload: dict[str, Any]) -> RepositoryPreflightReport:
    if payload.get("schema_version") != MANIFEST_SCHEMA_VERSION:
        raise ManifestError("Unsupported repository manifest schema version.")
    if payload.get("manifest_digest") != manifest_digest(payload):
        raise ManifestError("Repository manifest digest does not match its serialized selection.")
    inventory_data = payload.get("inventory")
    if not isinstance(inventory_data, dict):
        raise ManifestError("Repository manifest inventory is missing.")
    entries = tuple(RepositoryInventoryEntry(**item) for item in inventory_data.get("entries", []))
    paths = [item.path for item in entries]
    if paths != sorted(paths) or len(paths) != len(set(paths)):
        raise ManifestError("Repository manifest inventory paths must be unique and sorted.")
    inventory = RepositoryInventory(inventory_data["repository_url"], inventory_data["requested_ref"], inventory_data["resolved_commit"], entries, RepositoryMetadata(**inventory_data.get("metadata", {})))
    selected = tuple(RepositoryInventoryEntry(**item) for item in payload.get("selected_entries", []))
    inventory_by_path = {item.path: item for item in entries}
    if len(selected) != len({item.path for item in selected}) or any(inventory_by_path.get(item.path) != item for item in selected):
        raise ManifestError("Repository manifest selected entries do not match inventory.")
    counts = payload.get("counts", {})
    return RepositoryPreflightReport(inventory, tuple(DocumentationSelection(**item) for item in payload.get("documentation", [])),
        tuple(FileSelectionDecision(**item) for item in payload.get("decisions", [])), selected,
        counts["selected_file_count"], counts["rejected_file_count"], counts["total_bytes"], counts["estimated_chunks"],
        counts["estimated_embedding_requests"], tuple(payload.get("warnings", [])), tuple(payload.get("limit_violations", [])),
        PreflightLimits(**payload.get("limits", {})))
