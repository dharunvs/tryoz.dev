"""Application entrypoint."""

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.search import router as search_router
from app.api.sources import router as sources_router

app = FastAPI(title="TryOZ", version="0.1.0")
@app.get("/", include_in_schema=False)
def sources_list_page() -> FileResponse:
    return FileResponse("app/static/index.html")


@app.get("/sources/new", include_in_schema=False)
def add_source_page() -> FileResponse:
    return FileResponse("app/static/add-source.html")


@app.get("/search/playground", include_in_schema=False)
def search_playground_page() -> FileResponse:
    return FileResponse("app/static/search-playground.html")


app.include_router(search_router)
app.include_router(sources_router)
app.mount("/static", StaticFiles(directory="app/static"), name="static")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
