from fastapi.testclient import TestClient
import pytest

from app import store
from app.api import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DATABASE_URL", "")
    monkeypatch.setattr(store, "DB_PATH", tmp_path / "test.sqlite3")
    with TestClient(app) as test_client:
        yield test_client


def register(client, name):
    response = client.post("/api/auth/register", json={"username": name, "password": "TestPassword123!"})
    assert response.status_code == 200
    return {"Authorization": "Bearer " + response.json()["access_token"]}


def test_claims_are_persistent_and_private(client):
    alice, bob = register(client, "alice"), register(client, "bob")
    client.post("/api/demo/sample-workspace", headers=alice)
    docs = client.get("/api/documents", headers=alice).json()
    policy = next(d["id"] for d in docs if d["kind"] == "policy")
    assert client.post("/api/claims", headers=bob, json={"claim_type": "cashless", "policy_id": policy}).status_code == 404
    claim = client.post("/api/claims", headers=alice, json={"claim_type": "reimbursement", "policy_id": policy}).json()
    cid = claim["id"]
    assert client.get(f"/api/claims/{cid}", headers=bob).status_code == 404
    item = claim["items"][0]
    updated = client.put(f"/api/claims/{cid}", headers=alice, json={
        "status": "preparing", "notes": "Check receipt", "items": [{"id": item["id"], "completed": True}]})
    assert updated.status_code == 200
    assert client.get(f"/api/claims/{cid}", headers=alice).json()["items"][0]["completed"]
    assert client.put(f"/api/claims/{cid}", headers=alice, json={
        "status": "draft", "items": [{"id": "other", "completed": True}]}).status_code == 422
    assert client.get(f"/api/claims/{cid}/report.csv", headers=alice).status_code == 200
    assert client.delete(f"/api/claims/{cid}", headers=bob).status_code == 404
    assert client.delete(f"/api/claims/{cid}", headers=alice).status_code == 200


def test_preferences_and_reviewed_totals(client):
    alice, bob = register(client, "alice"), register(client, "bob")
    assert client.put("/api/preferences", headers=alice, json={"language": "Hindi"}).status_code == 200
    assert client.get("/api/preferences", headers=bob).json()["language"] == "English"
    assert client.get("/api/preferences", headers=alice).json()["language"] == "Hindi"
    client.post("/api/demo/sample-workspace", headers=alice)
    bill = next(d["id"] for d in client.get("/api/documents", headers=alice).json() if d["kind"] == "bill")
    for _ in range(2):
        analysis = client.post(f"/api/documents/{bill}/analyze", headers=alice).json()
        item = analysis["items"][0]
        item["amount"] = "125.00"
        assert client.put(f"/api/analyses/{analysis['analysis_id']}/review", headers=alice,
                          json={"items": [item]}).status_code == 200
    data = client.get("/api/analytics", headers=alice).json()
    assert data["reviewed_bills"] == 1 and data["total_inr"] == "125.00"
    assert client.get("/api/analytics", headers=bob).json()["total_inr"] == "0.00"
    store.init_db()  # Repeated migrations leave saved data intact.
    assert client.get("/api/preferences", headers=alice).json()["language"] == "Hindi"
