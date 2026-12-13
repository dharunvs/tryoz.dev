"""Application entrypoint."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.exception_handlers import http_exception_handler
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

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


app = FastAPI(
    title="Oz",
    version="0.2.0",
    lifespan=lifespan,
    # /docs belongs to the product site; the API reference lives under /api.
    docs_url="/api/docs",
    redoc_url=None,
    openapi_url="/api/openapi.json",
)

# The marketing site (web/) is a Vite single-page app: one index.html renders
# every page from the URL path. It is built into web/dist.
WEB_DIST = Path("web/dist")
SITE_PAGES = ("/", "/docs", "/contact", "/privacy-policy", "/terms-of-service", "/playground")
PLAYGROUND = "app/static/search-playground.html"


@app.middleware("http")
async def read_only_guard(request: Request, call_next):  # type: ignore[no-untyped-def]
    """Refuse source changes when the deployment is a read-only demo."""
    if (
        request.method not in {"GET", "HEAD", "OPTIONS"}
        and request.url.path.startswith("/sources")
        and get_settings().read_only
    ):
        return JSONResponse({"detail": "This deployment is read-only."}, status_code=403)
    response = await call_next(request)
    if request.url.path.startswith("/sources"):
        # The same URL serves an HTML page or JSON depending on Accept; without
        # Vary the browser hands the cached page to the page's own data fetch.
        response.headers["Vary"] = "Accept"
    return response


def _site_index() -> FileResponse:
    index = WEB_DIST / "index.html"
    # Without a built site (plain API development) fall back to the playground.
    return FileResponse(index if index.is_file() else PLAYGROUND)


@app.exception_handler(StarletteHTTPException)
async def html_not_found(request: Request, exc: StarletteHTTPException):
    # Browsers get the site's own 404 page; API clients keep the JSON error.
    index = WEB_DIST / "index.html"
    wants_html = "text/html" in request.headers.get("accept", "")
    if exc.status_code == 404 and request.method == "GET" and wants_html and index.is_file():
        return FileResponse(index, status_code=404)
    return await http_exception_handler(request, exc)


for _path in SITE_PAGES:
    app.add_api_route(_path, _site_index, include_in_schema=False)


@app.get("/docs/{section}", include_in_schema=False)
def docs_section(section: str) -> FileResponse:
    if section.endswith(".md"):
        markdown = WEB_DIST / "docs" / Path(section).name
        if not markdown.is_file():
            raise HTTPException(status_code=404)
        return FileResponse(markdown, media_type="text/markdown; charset=utf-8")
    return _site_index()


@app.get("/admin", include_in_schema=False)
def sources_list_page() -> FileResponse:
    return FileResponse("app/static/index.html")


@app.get("/sources/new", include_in_schema=False)
def add_source_page() -> FileResponse:
    return FileResponse("app/static/add-source.html")


@app.get("/search/playground", include_in_schema=False)
def legacy_playground_page() -> RedirectResponse:
    return RedirectResponse("/playground", status_code=301)


app.include_router(search_router)
app.include_router(libraries_router)
app.include_router(sources_router)
app.mount("/static", StaticFiles(directory="app/static"), name="static")
app.mount("/mcp", mcp_app)
for _folder in ("assets", "images"):
    if (WEB_DIST / _folder).is_dir():
        app.mount(f"/{_folder}", StaticFiles(directory=WEB_DIST / _folder), name=f"site-{_folder}")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
