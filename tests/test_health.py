from fastapi.testclient import TestClient

from backend.main import app


def test_health(tmp_path, monkeypatch):
    from backend.app.database import DATABASES
    from backend.scripts.seed_demo import seed

    monkeypatch.setitem(DATABASES, "demo-v1", tmp_path / "health.db")
    seed(DATABASES["demo-v1"])
    with TestClient(app) as client:
        response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["sqlite_version"]
