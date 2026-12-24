from fastapi.testclient import TestClient
import pytest

from app import accounts, store
from app.api import app


def test_profile_family_recovery_and_session_revocation(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DATABASE_URL", "")
    monkeypatch.setattr(store, "DB_PATH", tmp_path / "accounts.sqlite3")
    monkeypatch.setenv("SEHATSAATHI_WORKER_ENABLED", "false")
    monkeypatch.setenv("SEHATSAATHI_SMTP_HOST", "test.invalid")
    monkeypatch.setenv("SEHATSAATHI_MAIL_FROM", "test@example.invalid")
    monkeypatch.setenv("SEHATSAATHI_AUTH_SECRET", "x" * 32)
    sent = []
    monkeypatch.setattr(accounts, "deliver", lambda address, code, purpose: sent.append((address, code, purpose)))
    with TestClient(app) as client:
        def register(name):
            r = client.post("/api/auth/register", json={"username": name, "password": "OldPassword123!"})
            return {"Authorization": "Bearer " + r.json()["access_token"]}
        alice, bob = register("alice"), register("bob")
        assert client.put("/api/account/profile", headers=alice, json={
            "display_name": "Alice", "email": "alice@example.invalid"}).status_code == 200
        assert client.post("/api/account/email/request", headers=alice).status_code == 202
        _, code, _ = sent[-1]
        assert client.post("/api/account/email/verify", headers=bob, json={"code": code}).status_code == 422
        assert client.post("/api/account/email/verify", headers=alice, json={"code": code}).status_code == 200
        assert client.post("/api/account/email/verify", headers=alice, json={"code": code}).status_code == 422
        member = client.post("/api/account/family", headers=alice, json={"name": "Member", "relationship": "parent"}).json()["id"]
        assert client.delete(f"/api/account/family/{member}", headers=bob).status_code == 404
        assert client.get("/api/account/profile", headers=alice).json()["family"][0]["name"] == "Member"
        doc = client.post("/api/documents/upload", headers=alice, data={"kind": "bill"},
                          files={"file": ("bill.txt", b"Room | 100", "text/plain")}).json()["id"]
        assert client.put(f"/api/account/documents/{doc}/family", headers=bob,
                          json={"member_id": member}).status_code == 404
        assert client.put(f"/api/account/documents/{doc}/family", headers=alice,
                          json={"member_id": member}).status_code == 200
        assert client.get("/api/documents", headers=alice).json()[0]["member_id"] == member
        events = client.get("/api/account/audit", headers=alice).json()
        assert any(event["action"] == "PUT /api/account/documents/{doc_id}/family" for event in events)
        assert all(event["status"] == 404
                   for event in client.get("/api/account/audit", headers=bob).json()
                   if event["action"] == "PUT /api/account/documents/{doc_id}/family")
        assert client.post("/api/account/password/reset-request", json={"username": "alice"}).status_code == 202
        _, reset_code, purpose = sent[-1]
        assert purpose == "reset"
        assert client.post("/api/account/password/reset", json={"code": reset_code, "password": "NewPassword123!"}).status_code == 200
        assert client.get("/api/account/profile", headers=alice).status_code == 401
        assert client.post("/api/auth/login", json={"username": "alice", "password": "NewPassword123!"}).status_code == 200
