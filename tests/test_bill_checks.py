from fastapi.testclient import TestClient

from app import store
from app.api import app


def test_workspace_isolation_and_stated_totals(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DATABASE_URL", "")
    monkeypatch.setattr(store, "DB_PATH", tmp_path / "checks.sqlite3")
    monkeypatch.setenv("SEHATSAATHI_WORKER_ENABLED", "false")
    with TestClient(app) as client:
        token = client.post("/api/auth/register", json={"username": "checks", "password": "TestPassword123!"}).json()["access_token"]
        headers = {"Authorization": "Bearer " + token}
        text = b"Room | 100\nTests | 50\nSubtotal: 150\nTax: 10\nDiscount: 5\nGrand total: 155\nAmount paid: 100\nOutstanding amount: 55"
        upload = client.post("/api/documents/upload", headers=headers, data={"kind": "bill"},
                             files={"file": ("bill.txt", text, "text/plain")}).json()
        assert client.post("/api/demo/sample-workspace", headers=headers).status_code == 409
        result = client.post(f"/api/documents/{upload['id']}/analyze", headers=headers).json()
        checks = {check["code"]: check for check in result["quality_checks"]}
        assert checks["subtotal"]["status"] == "match"
        assert checks["final"]["status"] == "match"
        assert checks["balance"]["status"] == "match"
