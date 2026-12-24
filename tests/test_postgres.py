"""Run only against a disposable PostgreSQL database."""
import os
from uuid import uuid4

from fastapi.testclient import TestClient
import pytest

from app import store
from app.api import app


@pytest.mark.skipif(not os.getenv("SEHATSAATHI_TEST_POSTGRES_URL"), reason="Disposable PostgreSQL not configured")
def test_postgres_migrations_and_owned_workflow(monkeypatch):
    monkeypatch.setattr(store, "DATABASE_URL", os.environ["SEHATSAATHI_TEST_POSTGRES_URL"])
    monkeypatch.setenv("SEHATSAATHI_DB_SSLMODE", "disable")
    monkeypatch.setenv("SEHATSAATHI_WORKER_ENABLED", "false")
    username = "pg_" + uuid4().hex[:12]
    with TestClient(app) as client:
        response = client.post("/api/auth/register", json={"username": username, "password": "TestPassword123!"})
        headers = {"Authorization": "Bearer " + response.json()["access_token"]}
        assert client.post("/api/demo/sample-workspace", headers=headers).status_code == 200
        docs = client.get("/api/documents", headers=headers).json()
        bill = next(d["id"] for d in docs if d["kind"] == "bill")
        policy = next(d["id"] for d in docs if d["kind"] == "policy")
        analysis = client.post(f"/api/documents/{bill}/analyze", headers=headers).json()
        assert client.put(f"/api/analyses/{analysis['analysis_id']}/review", headers=headers,
                          json={"items": analysis["items"]}).status_code == 200
        assert client.post("/api/claims", headers=headers, json={"claim_type": "cashless", "policy_id": policy}).status_code == 201
        assert client.post("/api/assistant/ask", headers=headers, json={
            "question": "What does the policy say about room rent?", "policy_ids": [policy]}).status_code == 200
        assert client.get("/api/analytics", headers=headers).json()["reviewed_bills"] == 1
        store.init_db()
        assert client.delete("/api/account", headers=headers).status_code == 200
