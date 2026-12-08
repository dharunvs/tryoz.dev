"""Source configuration, ingestion-run, and Sources-list API routes."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import ipaddress
import json
import socket
from typing import Annotated
from urllib.parse import urlsplit
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Body, Depends, HTTPException, Query, Request, Response
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy import delete, func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.models import ChunkRecord, IngestionProgressEvent, IngestionRun, RepositoryPreflight, SourceRecord, SourceSyncManifest
from app.db.repository import ChunkRepository
from app.db.session import SessionLocal, get_session
from app.ingestion.embedder import build_embedder
from app.ingestion.pipeline import IngestionCancelled, IngestionPipeline
from app.ingestion.sources.repository import RepositorySourceError, load_repository_source, preflight_repository_source
from app.ingestion.sources.preflight import PreflightLimitExceeded
from app.ingestion.sources.manifest import ManifestError, canonical_json, deserialize_preflight, serialize_preflight
from app.schemas.source import Source

router = APIRouter(prefix="/sources", tags=["sources"])
SessionDependency = Annotated[Session, Depends(get_session)]
ACTIVE_STATUSES = {"queued", "running"}
STALE_AFTER = timedelta(hours=1)
PREFLIGHT_TTL = timedelta(hours=24)


def _safe_repository_url(source: Source) -> None:
    """Reject credential-bearing and private-network Git URLs before cloning."""
    parsed = urlsplit(str(source.url))
    if parsed.username or parsed.password:
        raise HTTPException(status_code=422, detail="Repository URLs must not contain credentials.")
    if parsed.scheme not in {"https", "http"}:
        raise HTTPException(status_code=422, detail="Only HTTP(S) repository URLs can be validated here.")
    if not parsed.hostname:
        raise HTTPException(status_code=422, detail="Repository URL must include a host.")
    try:
        addresses = {item[4][0] for item in socket.getaddrinfo(parsed.hostname, None)}
    except socket.gaierror as error:
        raise HTTPException(status_code=422, detail="Repository host could not be resolved.") from error
    for address in addresses:
        ip = ipaddress.ip_address(address)
        if not ip.is_global:
            raise HTTPException(status_code=422, detail="Repository host resolves to a private or reserved network.")


@router.post("/validate")
def validate_source(source: Source) -> dict[str, object]:
    """Resolve a ref and preview matching documentation without saving a source."""
    _safe_repository_url(source)
    try:
        report = preflight_repository_source(source)
    except RepositorySourceError as error:
        # RepositorySourceError intentionally contains no supplied URL, preventing
        # credential-bearing input from being echoed back to an operator.
        raise HTTPException(status_code=422, detail=str(error)) from error
    if report.selected_file_count == 0:
        raise HTTPException(status_code=422, detail="No files match the include/exclude patterns.")
    return {
        "resolved_commit": report.inventory.resolved_commit,
        "matching_file_count": report.selected_file_count,
        "rejected_file_count": report.rejected_file_count,
        "total_bytes": report.total_bytes,
        "estimated_chunks": report.estimated_chunks,
        "estimated_embedding_requests": report.estimated_embedding_requests,
        "selected_roots": report.selected_roots,
        "languages": report.languages,
        "versions": report.versions,
        "sample_selected_paths": report.sample_selected_paths,
        "sample_excluded_paths": report.sample_excluded_paths,
        "warnings": report.warnings,
        "limit_violations": report.limit_violations,
        "approved": report.approved,
        "decisions": [
            {"path": decision.path, "selected": decision.selected, "reason": decision.reason_code,
             "detail": decision.detail, "size": decision.size}
            for decision in report.decisions
        ],
    }


def _source_digest(source: Source) -> str:
    import hashlib
    # An unsaved source receives its stable ID from its name.  Normalize that
    # here as well, otherwise a preflight made with `id: null` can never match
    # the source created immediately afterwards.
    config = source.model_dump(mode="json")
    config["id"] = source.id or source.name
    return hashlib.sha256(canonical_json(config).encode()).hexdigest()


def _conflict(code: str, message: str) -> HTTPException:
    return HTTPException(status_code=409, detail={"code": code, "message": message})


def _preflight_payload(record: RepositoryPreflight) -> dict[str, object]:
    return {"preflight_id": str(record.id), "status": record.status, "resolved_commit": record.resolved_commit,
            "manifest_digest": record.manifest_digest, "report": record.report,
            "expires_at": record.expires_at.isoformat(), "approved_at": record.approved_at.isoformat() if record.approved_at else None}


def _expired(record: RepositoryPreflight) -> bool:
    return record.expires_at <= datetime.now(timezone.utc)


@router.post("/preflights", status_code=201)
def create_preflight(source: Source, session: SessionDependency) -> dict[str, object]:
    """Persist a reviewed, immutable selection before content is read."""
    _safe_repository_url(source)
    try:
        report = preflight_repository_source(source)
    except RepositorySourceError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    serialized = serialize_preflight(report, source)
    record = RepositoryPreflight(source_id=source.id if source.id and session.get(SourceRecord, source.id) else None,
        status="ready" if report.approved else "review_required", schema_version=serialized["schema_version"],
        source_config=serialized["source_config"], source_config_digest=_source_digest(source), resolved_commit=report.inventory.resolved_commit,
        manifest_digest=serialized["manifest_digest"], report=serialized, expires_at=datetime.now(timezone.utc) + PREFLIGHT_TTL)
    session.add(record); session.commit(); session.refresh(record)
    return _preflight_payload(record)


@router.get("/preflights/{preflight_id}")
def get_preflight(preflight_id: UUID, session: SessionDependency) -> dict[str, object]:
    record = session.get(RepositoryPreflight, preflight_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Preflight not found.")
    if _expired(record) and record.status not in {"consumed", "expired"}:
        record.status = "expired"; session.commit()
    return _preflight_payload(record)


@router.post("/preflights/{preflight_id}/approve")
def approve_preflight(preflight_id: UUID, background_tasks: BackgroundTasks, session: SessionDependency, payload: dict[str, list[str]] = Body(default_factory=dict)) -> dict[str, object]:
    record = session.get(RepositoryPreflight, preflight_id)
    if record is None: raise HTTPException(status_code=404, detail="Preflight not found.")
    if _expired(record):
        record.status = "expired"; session.commit(); raise _conflict("preflight_expired", "Preflight has expired.")
    accepted_violations = payload.get("accepted_violations", [])
    violations = [item["code"] for item in record.report.get("limit_violation_details", [])]
    if set(accepted_violations) != set(violations):
        raise HTTPException(status_code=422, detail="Approval must explicitly accept every reported limit violation.")
    record.status, record.limit_overrides, record.approved_at = "approved", {"accepted_violations": accepted_violations}, datetime.now(timezone.utc)
    paused = session.scalar(select(IngestionRun).where(IngestionRun.preflight_id == record.id, IngestionRun.status == "paused").order_by(IngestionRun.created_at.desc()))
    if paused:
        paused.status, paused.stage, paused.message, paused.finished_at = "queued", "queued", "Approval received; resuming with approved manifest.", None
    session.commit(); session.refresh(record)
    if paused:
        background_tasks.add_task(_run_sync, str(paused.id))
    return _preflight_payload(record)


def _run_payload(run: IngestionRun | None) -> dict[str, object] | None:
    if run is None:
        return None
    return {
        "id": str(run.id), "status": run.status, "stage": run.stage,
        "message": run.message, "error": run.error,
        "documents_discovered": run.documents_discovered,
        "documents_indexed": run.documents_indexed,
        "chunks_indexed": run.chunks_indexed,
        "resolved_commit": run.resolved_commit, "preflight_id": str(run.preflight_id) if run.preflight_id else None,
        "manifest_digest": run.manifest_digest,
        "cancel_requested": run.cancel_requested,
        "started_at": run.started_at.isoformat() if run.started_at else None,
        "finished_at": run.finished_at.isoformat() if run.finished_at else None,
        "created_at": run.created_at.isoformat(),
    }


def _record_progress(session: Session, run: IngestionRun, stage: str, message: str) -> None:
    """Persist a UI-visible state transition before continuing the worker."""
    run.stage, run.message = stage, message
    session.add(IngestionProgressEvent(run_id=run.id, stage=stage, message=message))
    session.commit()


def _get_run_or_404(session: Session, source_id: str, run_id: str) -> IngestionRun:
    try:
        run = session.get(IngestionRun, UUID(run_id))
    except ValueError as error:
        raise HTTPException(status_code=404, detail="Sync run not found.") from error
    if run is None or run.source_id != source_id:
        raise HTTPException(status_code=404, detail="Sync run not found.")
    return run


def _source_payload(source: SourceRecord, manifest: SourceSyncManifest | None, chunks: int, latest_run: IngestionRun | None) -> dict[str, object]:
    indexed_config = manifest.source_config if manifest else None
    config_changed = bool(indexed_config and indexed_config != _index_config(source))
    return {
        "id": source.id, "name": source.name, "type": source.type, "url": source.url,
        "branch": source.branch, "version": source.version,
        "include_globs": source.include_globs, "exclude_globs": source.exclude_globs,
        "last_synced_at": manifest.synced_at.isoformat() if manifest else None,
        "indexed_revision": manifest.resolved_commit if manifest else None,
        "configuration_changed": config_changed,
        "document_count": len(manifest.document_paths) if manifest else 0,
        "chunk_count": chunks, "latest_run": _run_payload(latest_run),
        "indexed_manifest": ({"resolved_commit": manifest.resolved_commit, "manifest_digest": manifest.manifest_digest,
            "preflight_id": str(manifest.preflight_id) if manifest.preflight_id else None, "synced_at": manifest.synced_at.isoformat(),
            "document_count": len(manifest.document_paths), "source_config": manifest.source_config} if manifest else None),
    }


def _index_config(source: SourceRecord) -> dict[str, object]:
    """Only settings that alter indexed content require another sync."""
    return {"type": source.type, "url": source.url, "branch": source.branch,
            "version": source.version, "include_globs": source.include_globs,
            "exclude_globs": source.exclude_globs}


def _expire_interrupted_runs(session: Session, source_id: str | None = None) -> None:
    """Convert abandoned in-process jobs into an actionable failed state."""
    statement = select(IngestionRun).where(IngestionRun.status.in_(ACTIVE_STATUSES))
    if source_id:
        statement = statement.where(IngestionRun.source_id == source_id)
    cutoff = datetime.now(timezone.utc) - STALE_AFTER
    changed = False
    for run in session.scalars(statement):
        if run.started_at and run.started_at < cutoff:
            run.status, run.stage = "failed", "stale"
            run.error, run.message, run.finished_at = "Sync appears to have been interrupted.", "The previous index is still available.", datetime.now(timezone.utc)
            changed = True
    if changed:
        session.commit()


@router.get("/{source_id}", response_model=None)
def get_source(source_id: str, request: Request, session: SessionDependency) -> dict[str, object] | FileResponse:
    """Return one source's retrieval provenance, or its operator-facing page."""
    if "text/html" in request.headers.get("accept", ""):
        return FileResponse("app/static/source-detail.html")
    _expire_interrupted_runs(session, source_id)
    source = session.get(SourceRecord, source_id)
    if source is None:
        raise HTTPException(status_code=404, detail="Source not found.")
    manifest = session.get(SourceSyncManifest, source_id)
    chunks = int(session.scalar(select(func.count(ChunkRecord.id)).where(ChunkRecord.source_id == source_id)) or 0)
    runs = list(session.scalars(select(IngestionRun).where(IngestionRun.source_id == source_id).order_by(IngestionRun.created_at.desc()).limit(1)))
    successful = session.scalar(select(IngestionRun).where(IngestionRun.source_id == source_id, IngestionRun.status == "completed").order_by(IngestionRun.finished_at.desc()))
    payload = _source_payload(source, manifest, chunks, runs[0] if runs else None)
    payload["last_successful_run"] = _run_payload(successful)
    payload["manifest_paths"] = manifest.document_paths if manifest else []
    return payload


@router.get("/{source_id}/syncs")
def list_syncs(
    source_id: str,
    session: SessionDependency,
    cursor: str | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> dict[str, object]:
    """Return paginated durable ingestion history for one source."""
    if session.get(SourceRecord, source_id) is None:
        raise HTTPException(status_code=404, detail="Source not found.")
    _expire_interrupted_runs(session, source_id)
    statement = select(IngestionRun).where(IngestionRun.source_id == source_id).order_by(IngestionRun.created_at.desc()).limit(limit + 1)
    if cursor:
        try:
            statement = statement.where(IngestionRun.id < UUID(cursor))
        except ValueError as error:
            raise HTTPException(status_code=422, detail="Invalid sync history cursor.") from error
    runs = list(session.scalars(statement))
    next_cursor = str(runs[limit].id) if len(runs) > limit else None
    return {"items": [_run_payload(run) for run in runs[:limit]], "next_cursor": next_cursor}


@router.get("")
def list_sources(
    session: SessionDependency,
    status: Annotated[str | None, Query(pattern="^(active|paused|failed|all)$")] = None,
    cursor: str | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 30,
) -> dict[str, object]:
    """Return paginated source summaries, including latest index and run state."""
    _expire_interrupted_runs(session)
    statement = select(SourceRecord).order_by(SourceRecord.created_at.desc(), SourceRecord.id.desc()).limit(limit + 1)
    if cursor:
        statement = statement.where(SourceRecord.id < cursor)
    sources = list(session.scalars(statement))
    next_cursor = sources[limit].id if len(sources) > limit else None
    sources = sources[:limit]
    if not sources:
        return {"items": [], "next_cursor": None}
    ids = [source.id for source in sources]
    manifests = {item.source_id: item for item in session.scalars(select(SourceSyncManifest).where(SourceSyncManifest.source_id.in_(ids)))}
    chunk_rows = session.execute(select(ChunkRecord.source_id, func.count(ChunkRecord.id)).where(ChunkRecord.source_id.in_(ids)).group_by(ChunkRecord.source_id)).all()
    chunks = {source_id: int(count) for source_id, count in chunk_rows}
    runs = list(session.scalars(select(IngestionRun).where(IngestionRun.source_id.in_(ids)).order_by(IngestionRun.created_at.desc())))
    latest_runs: dict[str, IngestionRun] = {}
    for run in runs:
        latest_runs.setdefault(run.source_id, run)
    items = [_source_payload(item, manifests.get(item.id), chunks.get(item.id, 0), latest_runs.get(item.id)) for item in sources]
    if status == "active":
        items = [item for item in items if item["latest_run"] and item["latest_run"]["status"] == "completed"]
    elif status == "paused":
        items = [item for item in items if item["latest_run"] and item["latest_run"]["status"] == "paused"]
    elif status == "failed":
        items = [item for item in items if item["latest_run"] and item["latest_run"]["status"] == "failed"]
    return {"items": items, "next_cursor": next_cursor}


@router.post("", status_code=201)
def create_source(source: Source, session: SessionDependency) -> dict[str, object]:
    _safe_repository_url(source)
    source_id = source.id or source.name
    if session.get(SourceRecord, source_id):
        raise HTTPException(status_code=409, detail="A source with this source ID already exists.")
    for existing in session.scalars(select(SourceRecord).where(SourceRecord.url == str(source.url))):
        if (
            existing.branch == source.branch
            and existing.version == source.version
            and existing.include_globs == source.include_globs
            and existing.exclude_globs == source.exclude_globs
        ):
            raise HTTPException(
                status_code=409,
                detail="This repository configuration already exists under a different source ID.",
            )
    record = SourceRecord(id=source_id, name=source.name, type=source.type.value, url=str(source.url), branch=source.branch, version=source.version, include_globs=source.include_globs, exclude_globs=source.exclude_globs)
    session.add(record)
    session.commit()
    session.refresh(record)
    return _source_payload(record, None, 0, None)


@router.patch("/{source_id}")
def update_source(source_id: str, source: Source, session: SessionDependency) -> dict[str, object]:
    """Update a saved configuration without changing its stable source ID."""
    _safe_repository_url(source)
    record = session.get(SourceRecord, source_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Source not found.")
    if source.id and source.id != source_id:
        raise HTTPException(status_code=422, detail="Source ID cannot be changed after creation.")
    record.name, record.type, record.url = source.name, source.type.value, str(source.url)
    record.branch, record.version = source.branch, source.version
    record.include_globs, record.exclude_globs = source.include_globs, source.exclude_globs
    session.commit()
    session.refresh(record)
    manifest = session.get(SourceSyncManifest, source_id)
    chunks = session.scalar(select(func.count(ChunkRecord.id)).where(ChunkRecord.source_id == source_id)) or 0
    latest_run = session.scalar(select(IngestionRun).where(IngestionRun.source_id == source_id).order_by(IngestionRun.created_at.desc()))
    return _source_payload(record, manifest, int(chunks), latest_run)


@router.post("/{source_id}/syncs", status_code=202)
def create_sync(source_id: str, background_tasks: BackgroundTasks, session: SessionDependency, payload: dict[str, str] = Body(default_factory=dict)) -> dict[str, object]:
    source = session.get(SourceRecord, source_id)
    if source is None:
        raise HTTPException(status_code=404, detail="Source not found.")
    _expire_interrupted_runs(session, source_id)
    queued = session.scalar(select(IngestionRun).where(IngestionRun.source_id == source_id, IngestionRun.status.in_(ACTIVE_STATUSES)))
    if queued:
        raise HTTPException(status_code=409, detail="A sync for this source is already queued or running.")
    preflight_id: UUID | None = None
    digest: str | None = None
    if payload.get("preflight_id"):
        try: preflight_id = UUID(payload["preflight_id"])
        except ValueError as error: raise HTTPException(status_code=422, detail="Invalid preflight ID.") from error
        preflight = session.get(RepositoryPreflight, preflight_id)
        if preflight is None or (preflight.source_id and preflight.source_id != source_id):
            raise HTTPException(status_code=404, detail="Preflight not found for this source.")
        if _expired(preflight): raise _conflict("preflight_expired", "Preflight has expired.")
        current = Source(id=source.id, name=source.name, type=source.type, url=source.url, branch=source.branch, version=source.version, include_globs=source.include_globs, exclude_globs=source.exclude_globs)
        if preflight.source_config_digest != _source_digest(current):
            raise _conflict("preflight_config_mismatch", "Preflight no longer matches source configuration.")
        if preflight.status == "consumed":
            raise _conflict("preflight_already_consumed", "Preflight has already been consumed.")
        if preflight.status not in {"ready", "approved"}:
            raise _conflict("preflight_requires_approval", "Preflight requires explicit approval before syncing.")
        try: deserialize_preflight(preflight.report)
        except ManifestError as error: raise _conflict("manifest_digest_mismatch", str(error)) from error
        digest = preflight.manifest_digest
    run = IngestionRun(source_id=source_id, status="queued", stage="queued", message="Waiting to start", preflight_id=preflight_id, manifest_digest=digest)
    session.add(run)
    session.commit()
    session.refresh(run)
    background_tasks.add_task(_run_sync, str(run.id))
    return _run_payload(run) or {}


@router.get("/{source_id}/syncs/{run_id}", response_model=None)
def get_sync(source_id: str, run_id: str, request: Request, session: SessionDependency) -> dict[str, object] | FileResponse:
    """Reloadable run state; clients may safely poll after reconnecting."""
    # This stable URL is both the human-facing run page and its JSON endpoint.
    # Browser navigation asks for HTML; fetch/EventSource requests continue to
    # receive durable run data at the documented API location.
    if "text/html" in request.headers.get("accept", ""):
        return FileResponse("app/static/ingestion-run.html")
    _expire_interrupted_runs(session, source_id)
    run = _get_run_or_404(session, source_id, run_id)
    source = session.get(SourceRecord, source_id)
    payload = _run_payload(run) or {}
    if run.preflight_id:
        preflight = session.get(RepositoryPreflight, run.preflight_id)
        payload["preflight"] = _preflight_payload(preflight) if preflight else None
    payload["source"] = {
        "id": source_id,
        "name": source.name if source else source_id,
        "url": source.url if source else None,
        "branch": source.branch if source else None,
        "version": source.version if source else None,
    }
    return payload


@router.get("/{source_id}/syncs/{run_id}/events")
def stream_sync_events(source_id: str, run_id: str, after: int = Query(0, ge=0)) -> StreamingResponse:
    """Stream persisted events, so a disconnected browser can resume with `after`."""
    def events():
        last_id = after
        # Keep the response alive while the job is active; a fresh DB session per
        # poll avoids holding a transaction open for the lifetime of the stream.
        while True:
            with SessionLocal() as session:
                run = _get_run_or_404(session, source_id, run_id)
                rows = list(session.scalars(
                    select(IngestionProgressEvent)
                    .where(IngestionProgressEvent.run_id == run.id, IngestionProgressEvent.id > last_id)
                    .order_by(IngestionProgressEvent.id)
                ))
                for event in rows:
                    last_id = event.id
                    yield f"id: {event.id}\nevent: progress\ndata: {json.dumps({'stage': event.stage, 'message': event.message})}\n\n"
                payload = _run_payload(run) or {}
                yield f"event: status\ndata: {json.dumps(payload)}\n\n"
                terminal = run.status in {"completed", "failed", "cancelled"}
            if terminal or run.status == "paused":
                break
            import time
            time.sleep(1)
    return StreamingResponse(events(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@router.post("/{source_id}/syncs/{run_id}/cancel")
def cancel_sync(source_id: str, run_id: str, session: SessionDependency) -> dict[str, object]:
    run = _get_run_or_404(session, source_id, run_id)
    if run.status in {"completed", "failed", "cancelled"}:
        return _run_payload(run) or {}
    run.cancel_requested = True
    if run.status == "queued":
        run.status, run.stage, run.message, run.finished_at = "cancelled", "cancelled", "Cancelled before work began.", datetime.now(timezone.utc)
    session.add(IngestionProgressEvent(run_id=run.id, stage="cancel_requested", message="Cancellation requested. The prior successful index remains searchable."))
    session.commit()
    return _run_payload(run) or {}


def _run_sync(run_id: str) -> None:
    """Execute one sync after its request returns, retaining failure detail."""
    with SessionLocal() as session:
        run = session.get(IngestionRun, UUID(run_id))
        if run is None or run.status == "cancelled":
            return
        source = session.get(SourceRecord, run.source_id)
        if source is None:
            run.status, run.error, run.finished_at = "failed", "Source was deleted before sync began.", datetime.now(timezone.utc)
            session.commit()
            return
        run.status, run.stage, run.message, run.started_at = "running", "cloning", "Cloning repository", datetime.now(timezone.utc)
        session.add(IngestionProgressEvent(run_id=run.id, stage="cloning", message="Cloning repository"))
        session.commit()
        try:
            source_input = Source(id=source.id, name=source.name, type=source.type, url=source.url, branch=source.branch, version=source.version, include_globs=source.include_globs, exclude_globs=source.exclude_globs)
            _record_progress(session, run, "discovering", "Discovering documentation files")
            if run.preflight_id:
                stored = session.get(RepositoryPreflight, run.preflight_id)
                if stored is None or _expired(stored):
                    raise RepositorySourceError("The selected preflight is no longer available.")
                if stored.source_config_digest != _source_digest(source_input):
                    raise RepositorySourceError("Preflight no longer matches source configuration.")
                preflight = deserialize_preflight(stored.report)
            else:
                preflight = preflight_repository_source(source_input)
                serialized = serialize_preflight(preflight, source_input)
                stored = RepositoryPreflight(source_id=source.id, status="ready" if preflight.approved else "review_required", schema_version=serialized["schema_version"], source_config=serialized["source_config"], source_config_digest=_source_digest(source_input), resolved_commit=preflight.inventory.resolved_commit, manifest_digest=serialized["manifest_digest"], report=serialized, expires_at=datetime.now(timezone.utc) + PREFLIGHT_TTL)
                session.add(stored); session.commit(); session.refresh(stored)
                run.preflight_id, run.manifest_digest = stored.id, stored.manifest_digest
            if not preflight.approved and not (run.preflight_id and stored.status == "approved"):
                raise PreflightLimitExceeded(preflight)
            documents = load_repository_source(source_input, preflight=preflight)
            run.documents_discovered = len(documents)
            run.resolved_commit = documents[0].metadata.commit_sha if documents else None
            _record_progress(session, run, "chunking", f"Discovered {len(documents)} matching documentation files")
            if run.cancel_requested:
                run.status, run.stage, run.message, run.finished_at = "cancelled", "cancelled", "Cancelled before index persistence.", datetime.now(timezone.utc)
                session.add(IngestionProgressEvent(run_id=run.id, stage="cancelled", message=run.message))
                session.commit()
                return
            pipeline = IngestionPipeline(ChunkRepository(session), build_embedder(get_settings()))
            _record_progress(session, run, "embedding", "Chunking and embedding documents")
            report = pipeline.ingest_documents(
                documents,
                source_id=source.id,
                before_persist=lambda: _cancel_requested(session, run.id),
                resolved_commit=run.resolved_commit,
                source_config=_index_config(source),
                preflight_id=run.preflight_id,
                manifest_digest=run.manifest_digest,
            )
            if run.preflight_id:
                stored = session.get(RepositoryPreflight, run.preflight_id)
                if stored:
                    stored.status, stored.consumed_at = "consumed", datetime.now(timezone.utc)
            run.status, run.stage, run.message = "completed", "persisting", "Index updated"
            run.documents_discovered, run.documents_indexed, run.chunks_indexed = report.documents_discovered, report.documents_ingested, report.chunks_indexed
            session.add(IngestionProgressEvent(run_id=run.id, stage="persisting", message="Index updated atomically"))
        except IngestionCancelled:
            session.rollback()
            run = session.get(IngestionRun, UUID(run_id))
            if run is None:
                return
            run.status, run.stage, run.message, run.finished_at = "cancelled", "cancelled", "Cancelled before atomic persistence.", datetime.now(timezone.utc)
            session.add(IngestionProgressEvent(run_id=run.id, stage="cancelled", message=run.message))
        except PreflightLimitExceeded as error:
            session.rollback()
            run = session.get(IngestionRun, UUID(run_id))
            if run is None:
                return
            run.status, run.stage, run.error, run.message = "paused", "preflight_review", str(error), "Preflight limits require operator review; no content was read."
            session.add(IngestionProgressEvent(run_id=run.id, stage="preflight_review", message=run.message))
        except Exception as error:
            session.rollback()
            run = session.get(IngestionRun, UUID(run_id))
            if run is None:
                return
            run.status, run.stage, run.error, run.message = "failed", "failed", str(error), "The sync did not complete."
        run.finished_at = datetime.now(timezone.utc)
        session.commit()


def _cancel_requested(session: Session, run_id: UUID) -> bool:
    """Refresh worker state so cancellation from another request is observed."""
    run = session.get(IngestionRun, run_id)
    if run is None:
        return True
    session.refresh(run)
    return run.cancel_requested


@router.delete("/{source_id}", status_code=204)
def delete_source(source_id: str, session: SessionDependency, delete_chunks: bool = True) -> Response:
    source = session.get(SourceRecord, source_id)
    if source is None:
        raise HTTPException(status_code=404, detail="Source not found.")
    active_runs = list(session.scalars(select(IngestionRun).where(IngestionRun.source_id == source_id, IngestionRun.status.in_(ACTIVE_STATUSES))))
    if active_runs:
        for run in active_runs:
            run.cancel_requested = True
            if run.status == "queued":
                run.status, run.stage, run.message, run.finished_at = "cancelled", "cancelled", "Cancelled because the source is being deleted.", datetime.now(timezone.utc)
            session.add(IngestionProgressEvent(run_id=run.id, stage="cancel_requested", message="Cancellation requested before source deletion."))
        session.commit()
        raise HTTPException(status_code=409, detail="Active syncs are being cancelled. Retry deletion once they finish.")
    if delete_chunks:
        session.execute(delete(ChunkRecord).where(ChunkRecord.source_id == source_id))
        session.execute(delete(SourceSyncManifest).where(SourceSyncManifest.source_id == source_id))
    session.execute(delete(IngestionRun).where(IngestionRun.source_id == source_id))
    session.delete(source)
    try:
        session.commit()
    except SQLAlchemyError as error:
        session.rollback()
        raise HTTPException(status_code=503, detail="Could not delete this source.") from error
    return Response(status_code=204)
