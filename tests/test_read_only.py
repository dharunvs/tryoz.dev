from fastapi.testclient import TestClient

from app.main import app


def test_read_only_mode_refuses_source_changes(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setenv("READ_ONLY", "true")
    client = TestClient(app)

    assert client.post("/sources", json={}).status_code == 403
    assert client.delete("/sources/anything").status_code == 403
    assert client.get("/health").status_code == 200
