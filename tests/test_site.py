"""Check the public cookie API with a disposable SQLite or CI Postgres database."""
import os
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app import site, store


@pytest.fixture
def web(monkeypatch, tmp_path):
    monkeypatch.setattr(store, "DATABASE_URL", os.getenv("SEHATSAATHI_TEST_POSTGRES_URL", ""))
    monkeypatch.setattr(store, "DB_PATH", tmp_path / "web.sqlite3")
    monkeypatch.setenv("SEHATSAATHI_DB_SSLMODE", "disable")
    monkeypatch.setenv("SEHATSAATHI_WORKER_ENABLED", "false")
    monkeypatch.setattr(site.api, "SYNTHETIC_ONLY", True)
    monkeypatch.setattr(site, "SECURE", True)
    monkeypatch.setattr(site, "COOKIE", "__Host-sehatsathi")
    with TestClient(site.site, base_url="https://testserver") as client:
        yield client


def test_public_site_rejects_cross_site_writes_and_private_api(web):
    assert web.get("/web/session").json() is None
    assert web.get("/web/history").status_code == 401
    assert web.post("/web/examples").status_code == 403
    web.headers["X-SehatSathi"] = "1"
    assert web.post("/web/examples", headers={"Sec-Fetch-Site": "cross-site"}).status_code == 403
    assert web.post("/web/examples").status_code == 401
    assert web.post("/api/documents").status_code == 404
    assert web.get("/docs").status_code == 404
    assert set(web.get("/web/example").json()) == {"bill", "policy"}


def test_account_storage_key_and_history_boundaries(web):
    web.headers["X-SehatSathi"] = "1"
    first = {"username": "web_" + uuid4().hex[:12], "password": "SyntheticTest123!"}
    second = {**first, "username": "web_" + uuid4().hex[:12]}
    registration = web.post("/web/auth/register", json=first)
    assert registration.status_code == 200
    cookie = registration.headers["set-cookie"].lower()
    assert all(s in cookie for s in ("secure", "httponly", "samesite=strict", "path=/"))
    assert "access_token" not in registration.json()
    session = web.get("/web/session")
    assert session.json() == registration.json()
    assert session.headers["cache-control"] == "no-store"
    assert web.post("/web/examples").is_success
    documents = web.get("/web/history").json()["documents"]
    assert len(documents) == 2
    token = web.cookies[site.COOKIE]
    assert web.post("/web/logout").is_success
    assert store.session_owner(token) is None
    assert web.get("/web/session").json() is None
    other = web.post("/web/auth/register", json=second).json()
    assert other["storage_key"] != session.json()["storage_key"]
    assert not web.get("/web/history").json()["documents"]
    assert web.delete("/web/examples/" + documents[0]["id"]).status_code == 404
    assert web.delete("/web/account").is_success
    assert web.post("/web/auth/login", json=first).json() == session.json()
    assert web.delete("/web/account").is_success
    fresh = web.post("/web/auth/register", json=first).json()
    for key in ("storage_key", "device_namespace"):
        assert fresh[key] != session.json()[key]
    assert web.delete("/web/account").is_success
