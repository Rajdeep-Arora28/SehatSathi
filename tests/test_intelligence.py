import io
import json

from fastapi.testclient import TestClient
from reportlab.pdfgen import canvas
import pytest

from app import assistant, jobs, store
from app.api import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DATABASE_URL", "")
    monkeypatch.setattr(store, "DB_PATH", tmp_path / "intelligence.sqlite3")
    monkeypatch.setenv("SEHATSAATHI_WORKER_ENABLED", "false")
    monkeypatch.delenv("SEHATSAATHI_ENABLE_EXTERNAL_AI", raising=False)
    with TestClient(app) as client:
        yield client


def auth(client, name):
    r = client.post("/api/auth/register", json={"username": name, "password": "TestPassword123!"})
    return {"Authorization": "Bearer " + r.json()["access_token"]}


def policy_pdf():
    out = io.BytesIO()
    pdf = canvas.Canvas(out)
    pdf.drawString(40, 750, "Policy name: Sample Health")
    pdf.drawString(40, 730, "Co-payment: 10%")
    pdf.drawString(40, 710, "Room rent limit: INR 3000 per day")
    pdf.save()
    return out.getvalue()


def test_policy_comparison_chat_and_deletion(client):
    alice, bob = auth(client, "alice"), auth(client, "bob")
    bill = client.post("/api/documents/upload", headers=alice, data={"kind": "bill"},
                       files={"file": ("bill.txt", b"Room charge | 2500", "text/plain")}).json()["id"]
    analysis = client.post(f"/api/documents/{bill}/analyze", headers=alice).json()
    assert client.put(f"/api/analyses/{analysis['analysis_id']}/review", headers=alice,
                      json={"items": analysis["items"]}).status_code == 200
    policy = client.post("/api/processing/upload", headers=alice, data={"kind": "policy"},
                         files={"file": ("policy.pdf", policy_pdf(), "application/pdf")}).json()["document_id"]
    assert jobs.process_one()
    assert client.put(f"/api/processing/{policy}/review", headers=alice,
                      json={"fields": {"copayment": "10%"}}).status_code == 200
    payload = {"bill_id": bill, "policy_id": policy}
    result = client.post("/api/comparison", headers=alice, json=payload)
    assert result.status_code == 200 and result.json()["items"][0]["evidence"]
    assert client.post("/api/comparison", headers=bob, json=payload).status_code == 404
    estimate = client.post("/api/comparison/estimate", headers=alice, json={
        **payload, "eligible_indices": [0], "deductible": "100.00",
        "remaining_limit": "5000.00", "confirm_assumptions": True})
    assert estimate.status_code == 200, estimate.text
    assert estimate.json()["estimated_insurer_contribution"] == "2160.00"
    assert estimate.json()["estimated_patient_share"] == "340.00"
    asked = client.post("/api/assistant/ask", headers=alice, json={
        "question": "What is my room rent limit?", "policy_ids": [policy]})
    assert asked.status_code == 200
    cid = asked.json()["conversation_id"]
    assert asked.json()["sources"][0]["page"] == 1
    assert client.get(f"/api/assistant/conversations/{cid}", headers=bob).status_code == 404
    assert client.post("/api/assistant/ask", headers=bob, json={
        "question": "Room rent?", "policy_ids": [policy]}).status_code == 404
    assert client.post("/api/assistant/ask", headers=alice, json={
        "question": "Room rent?", "policy_ids": [policy], "allow_external": True}).status_code == 403
    assert client.delete(f"/api/documents/{policy}", headers=alice).status_code == 200
    assert client.get(f"/api/assistant/conversations/{cid}", headers=alice).status_code == 404


def test_external_provider_schema_and_budget(client, monkeypatch):
    alice = auth(client, "alice")
    client.post("/api/demo/sample-workspace", headers=alice)
    policy = next(d["id"] for d in client.get("/api/documents", headers=alice).json() if d["kind"] == "policy")
    monkeypatch.setenv("SEHATSAATHI_ENABLE_EXTERNAL_AI", "true")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("SEHATSAATHI_OPENAI_MODEL", "test-model")
    monkeypatch.setenv("SEHATSAATHI_AI_DAILY_USER_LIMIT", "1")
    def fake_post(url, **kwargs):
        evidence = json.loads(kwargs["json"]["input"])["evidence"]
        body = {"answer": "Check the cited wording.", "citation_ids": [evidence[0]["id"]]}
        class Reply:
            def raise_for_status(self):
                pass
            def json(self):
                return {"output": [{"type": "message", "content": [{"type": "output_text", "text": json.dumps(body)}]}]}
        return Reply()
    monkeypatch.setattr(assistant.requests, "post", fake_post)
    payload = {"question": "What is the room rent limit?", "policy_ids": [policy], "allow_external": True}
    assert client.post("/api/assistant/ask", headers=alice, json=payload).json()["mode"] == "external"
    assert client.post("/api/assistant/ask", headers=alice, json=payload).status_code == 429


def test_local_semantic_index_is_cached_and_used(client, monkeypatch):
    from app import semantic
    alice = auth(client, "alice")
    client.post("/api/demo/sample-workspace", headers=alice)
    policy = next(d["id"] for d in client.get("/api/documents", headers=alice).json() if d["kind"] == "policy")
    monkeypatch.setenv("SEHATSAATHI_EMBEDDING_PATH", "configured-test-path")
    monkeypatch.setenv("SEHATSAATHI_EMBEDDING_VERSION", "test-v1")
    calls = []
    def encode(texts, *, query=False):
        calls.append(query)
        return [[1.0, 0.0] for _ in texts]
    monkeypatch.setattr(semantic, "encode", encode)
    for _ in range(2):
        response = client.post("/api/assistant/ask", headers=alice, json={
            "question": "Accommodation", "policy_ids": [policy]})
        assert response.status_code == 200 and response.json()["sources"]
    assert calls.count(False) == 1


def test_provider_failure_returns_local_evidence(client, monkeypatch):
    alice = auth(client, "alice")
    client.post("/api/demo/sample-workspace", headers=alice)
    policy = next(d["id"] for d in client.get("/api/documents", headers=alice).json() if d["kind"] == "policy")
    monkeypatch.setenv("SEHATSAATHI_ENABLE_EXTERNAL_AI", "true")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("SEHATSAATHI_OPENAI_MODEL", "test-model")
    def fail(*args, **kwargs):
        raise assistant.requests.Timeout()
    monkeypatch.setattr(assistant.requests, "post", fail)
    response = client.post("/api/assistant/ask", headers=alice, json={
        "question": "What is the room rent limit?", "policy_ids": [policy], "allow_external": True})
    assert response.status_code == 200
    assert response.json()["mode"] == "local"
    assert response.json()["warning"] == "provider_unavailable"
    assert response.json()["sources"]
