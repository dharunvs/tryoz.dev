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
    assert client.get("/api/openapi.json").json()["info"]["title"] == "Oz"


def test_docs_markdown_cannot_escape_its_folder() -> None:
    assert client.get("/docs/..%2F..%2Fpyproject.toml.md").status_code == 404


def test_legacy_playground_redirects() -> None:
    response = client.get("/search/playground", follow_redirects=False)
    assert response.status_code == 301
    assert response.headers["location"] == "/playground"


def test_unknown_page_returns_html_404_for_browsers_and_json_for_api() -> None:
    from app.main import WEB_DIST

    api = client.get("/no-such-page")
    assert api.status_code == 404
    assert api.headers["content-type"].startswith("application/json")
    html = client.get("/no-such-page", headers={"accept": "text/html"})
    assert html.status_code == 404
    if (WEB_DIST / "index.html").is_file():
        assert html.headers["content-type"].startswith("text/html")
