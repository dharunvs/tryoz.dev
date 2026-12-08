"""Application entrypoint."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.search import libraries_router
from app.api.search import router as search_router
from app.api.sources import router as sources_router
from app.config import get_settings
from app.mcp.server import mcp

# Build the MCP ASGI app first: its session manager must exist before the
# FastAPI lifespan starts it.
mcp_app = mcp.streamable_http_app()


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    async with mcp.session_manager.run():
        yield


app = FastAPI(title="TryOZ", version="0.2.0", lifespan=lifespan)


@app.middleware("http")
async def read_only_guard(request: Request, call_next):  # type: ignore[no-untyped-def]
    """Refuse source changes when the deployment is a read-only demo."""
    if (
        request.method not in {"GET", "HEAD", "OPTIONS"}
        and request.url.path.startswith("/sources")
        and get_settings().read_only
    ):
        return JSONResponse({"detail": "This deployment is read-only."}, status_code=403)
    return await call_next(request)


@app.get("/", include_in_schema=False)
def home_page() -> FileResponse:
    return FileResponse("app/static/search-playground.html")


@app.get("/admin", include_in_schema=False)
def sources_list_page() -> FileResponse:
    return FileResponse("app/static/index.html")


@app.get("/sources/new", include_in_schema=False)
def add_source_page() -> FileResponse:
    return FileResponse("app/static/add-source.html")


@app.get("/search/playground", include_in_schema=False)
def search_playground_page() -> FileResponse:
    return FileResponse("app/static/search-playground.html")


app.include_router(search_router)
app.include_router(libraries_router)
app.include_router(sources_router)
app.mount("/static", StaticFiles(directory="app/static"), name="static")
app.mount("/mcp", mcp_app)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
