"""MCP server exposing version-aware documentation search to coding agents.

Two transports share the same tools:

* Streamable HTTP, mounted by the FastAPI app at ``/mcp`` for remote clients.
* stdio, for a local agent: ``python -m app.mcp.server``.
"""

from __future__ import annotations

from os import getenv

import anyio
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings

from app.config import get_settings
from app.db.repository import ChunkRepository
from app.db.session import SessionLocal
from app.ingestion.embedder import build_embedder
from app.retrieval.catalog import (
    LibraryNotFoundError,
    VersionNotFoundError,
    list_indexed_versions,
    resolve_version,
)
from app.retrieval.reranker import CrossEncoderReranker
from app.retrieval.service import RetrievalService
from app.schemas.search import SearchResult

MAX_RESULTS = 10
INSTRUCTIONS = (
    "TryOZ serves documentation pinned to exact library versions. Call list_libraries "
    "to see what is indexed, then search_docs with the library and the version the "
    "project actually uses (from its lockfile or requirements). Cite the returned "
    "source URLs when you rely on a passage."
)


def _transport_security() -> TransportSecuritySettings:
    # Remote clients reach the server through a public hostname, so DNS-rebinding
    # protection (meant for servers bound to a developer's localhost) is only
    # enforced when explicit hosts are configured.
    hosts = [item.strip() for item in getenv("MCP_ALLOWED_HOSTS", "").split(",") if item.strip()]
    if not hosts:
        return TransportSecuritySettings(enable_dns_rebinding_protection=False)
    return TransportSecuritySettings(enable_dns_rebinding_protection=True, allowed_hosts=hosts)


mcp = FastMCP(
    "tryoz",
    instructions=INSTRUCTIONS,
    stateless_http=True,
    json_response=True,
    streamable_http_path="/",
    transport_security=_transport_security(),
)


def _format_result(rank: int, result: SearchResult) -> str:
    heading = " > ".join(result.heading_path) or result.document_path
    citation = result.source_url or result.document_path
    return f"### {rank}. {heading}\nSource: {citation}\n\n{result.content.strip()}"


def _list_libraries() -> str:
    with SessionLocal() as session:
        versions = list_indexed_versions(session)
    if not versions:
        return "No documentation is indexed yet."
    lines: dict[str, list[str]] = {}
    for item in versions:
        lines.setdefault(item.library, []).append(f"{item.version} ({item.chunk_count} chunks)")
    return "\n".join(f"- {library}: {', '.join(entries)}" for library, entries in lines.items())


def _search_docs(query: str, library: str, version: str | None, limit: int) -> str:
    settings = get_settings()
    reranker = CrossEncoderReranker(settings.reranker_model) if settings.reranker_enabled else None
    with SessionLocal() as session:
        try:
            indexed = resolve_version(session, library, version)
        except (LibraryNotFoundError, VersionNotFoundError) as error:
            return str(error)
        service = RetrievalService(build_embedder(settings), ChunkRepository(session), reranker)
        response = service.search(query, max(1, min(limit, MAX_RESULTS)), indexed.source_id)
    if not response.results:
        return f"No passages in {indexed.library} {indexed.version} matched: {query}"
    header = f"{indexed.library} {indexed.version} — top {len(response.results)} passages for: {query}"
    return "\n\n".join([header, *(_format_result(i, r) for i, r in enumerate(response.results, start=1))])


@mcp.tool()
async def list_libraries() -> str:
    """List indexed libraries and the exact versions available for each."""
    return await anyio.to_thread.run_sync(_list_libraries)


@mcp.tool()
async def search_docs(query: str, library: str, version: str | None = None, limit: int = 5) -> str:
    """Search one library's documentation at a specific version.

    Args:
        query: What you need to know, in natural language.
        library: Library name as shown by list_libraries, e.g. "fastapi".
        version: Exact indexed version (e.g. "0.115.0") or commit SHA. Omit for the newest.
        limit: Number of passages to return (1-10).
    """
    return await anyio.to_thread.run_sync(_search_docs, query, library, version, limit)


if __name__ == "__main__":
    mcp.run()
