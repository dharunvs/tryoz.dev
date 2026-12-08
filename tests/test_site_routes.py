from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_site_pages_render_html() -> None:
    for path in ("/", "/docs", "/docs/quickstart", "/contact", "/playground"):
        response = client.get(path)
        assert response.status_code == 200, path
        assert "text/html" in response.headers["content-type"], path


def test_api_reference_moved_under_api() -> None:
    assert client.get("/api/docs").status_code == 200
    assert client.get("/api/openapi.json").json()["info"]["title"] == "TryOZ"


def test_docs_markdown_cannot_escape_its_folder() -> None:
    assert client.get("/docs/..%2F..%2Fpyproject.toml.md").status_code == 404


def test_legacy_playground_redirects() -> None:
    response = client.get("/search/playground", follow_redirects=False)
    assert response.status_code == 301
    assert response.headers["location"] == "/playground"
