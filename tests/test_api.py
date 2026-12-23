from fastapi.testclient import TestClient
from uuid import uuid4
import hashlib
from collections import deque
import time

from app.api import app, build_checklist, parse_bill_text, retrieve_policy, PolicyClause
from app import api as api_module
from app import serve
from app import store


def test_bill_parser_skips_total_and_flags_repeat():
    review = parse_bill_text("Blood test | 100\nBlood test | 100\nGrand total | 200")
    assert len(review.items) == 2
    assert review.total == 200
    assert review.possible_duplicates == ["Blood test"]


def test_policy_lookup_cites_matching_clause_and_abstains():
    clauses = [PolicyClause(clause_id="p1", title="Room limit", text="Room rent has a daily limit", page=4)]
    answer = retrieve_policy("room rent limit", clauses)
    assert answer.citations[0].page == 4
    missing = retrieve_policy("maternity waiting period", clauses)
    assert missing.needs_human_review and not missing.citations


def test_checklist_marks_documents_to_check():
    result = build_checklist("Invoice for services", "Policy schedule says limit applies")
    states = {item.label: item.status for item in result}
    assert states["Itemised hospital bill"] == "mentioned"
    assert states["Policy schedule"] == "mentioned"
    assert states["Discharge summary"] == "check"


def test_workspace_requires_authentication():
    with TestClient(app) as client:
        assert client.get("/api/documents").status_code == 401
        assert client.post("/api/bills/parse-text", json={"text": "Room | 100"}).status_code == 401
        assert client.post("/api/policies/retrieve", json={
            "question": "room rent", "clauses": [{"clause_id": "c1", "title": "Room rent", "text": "Limit applies", "page": 1}]
        }).status_code == 401
        assert client.post("/api/claims/checklist", json={"bill_text": "Invoice | 100"}).status_code == 401
        assert client.post("/api/bills/export.csv", json={"text": "Room | 100"}).status_code == 401


def test_user_can_save_reviewed_analysis():
    with TestClient(app) as client:
        username = "reviewer_test"
        registered = client.post("/api/auth/register", json={"username": username, "password": "UniqueReviewPassword1"})
        if registered.status_code == 409:
            login = client.post("/api/auth/login", json={"username": username, "password": "UniqueReviewPassword1"})
            token = login.json()["access_token"]
        else:
            assert registered.status_code == 200
            token = registered.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        upload = client.post("/api/documents/upload", headers=headers, data={"kind": "bill"}, files={"file": ("bill.txt", b"Room charge | 100", "text/plain")})
        assert upload.status_code == 200
        analysis = client.post(f"/api/documents/{upload.json()['id']}/analyze", headers=headers)
        assert analysis.status_code == 200
        item = analysis.json()["items"][0]
        item["amount"] = "125.00"
        saved = client.put(f"/api/analyses/{analysis.json()['analysis_id']}/review", headers=headers, json={"items": [item]})
        assert saved.status_code == 200
        assert saved.json()["total"] == "125.00"


def test_deleting_bill_removes_its_analysis():
    with TestClient(app) as client:
        username = "delete_test"
        registered = client.post("/api/auth/register", json={"username": username, "password": "UniqueDeletePassword1"})
        token = registered.json()["access_token"] if registered.status_code == 200 else client.post(
            "/api/auth/login", json={"username": username, "password": "UniqueDeletePassword1"}
        ).json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        upload = client.post("/api/documents/upload", headers=headers, data={"kind": "bill"}, files={"file": ("bill.txt", b"Room | 150", "text/plain")})
        doc_id = upload.json()["id"]
        analysis = client.post(f"/api/documents/{doc_id}/analyze", headers=headers).json()
        assert client.delete(f"/api/documents/{doc_id}", headers=headers).json()["deleted"]
        assert all(row["id"] != analysis["analysis_id"] for row in client.get("/api/analyses", headers=headers).json())


def test_analysis_report_is_private_and_valid_pdf():
    with TestClient(app) as client:
        username = "report_test"
        registered = client.post("/api/auth/register", json={"username": username, "password": "UniqueReportPassword1"})
        token = registered.json()["access_token"] if registered.status_code == 200 else client.post(
            "/api/auth/login", json={"username": username, "password": "UniqueReportPassword1"}
        ).json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        upload = client.post("/api/documents/upload", headers=headers, data={"kind": "bill"}, files={"file": ("bill.txt", b"Room charge | 150", "text/plain")})
        analysis = client.post(f"/api/documents/{upload.json()['id']}/analyze", headers=headers).json()
        report = client.get(f"/api/analyses/{analysis['analysis_id']}/report.pdf", headers=headers)
        assert report.status_code == 200
        assert report.content.startswith(b"%PDF")
        assert client.get(f"/api/analyses/{analysis['analysis_id']}/report.pdf").status_code == 401


def test_pdf_text_extraction_preserves_page_marker():
    import io
    from reportlab.pdfgen import canvas
    from app.api import extract_text

    stream = io.BytesIO()
    pdf = canvas.Canvas(stream)
    pdf.drawString(50, 750, "Room rent limit")
    pdf.showPage()
    pdf.drawString(50, 750, "Claim documents")
    pdf.save()
    text = extract_text("policy.pdf", stream.getvalue())
    assert "[PAGE 1]" in text and "Room rent limit" in text
    assert "[PAGE 2]" in text and "Claim documents" in text


def test_api_returns_security_headers():
    with TestClient(app) as client:
        response = client.get("/health")
        assert response.headers["x-content-type-options"] == "nosniff"
        assert response.headers["x-frame-options"] == "DENY"


def test_metrics_endpoint_is_prometheus_compatible_and_request_id_is_safe():
    with TestClient(app) as client:
        response = client.get("/metrics", headers={"X-Request-ID": "bad id!"})
        assert response.status_code == 200
        assert "sehatsaathi_http_requests_total" in response.text
        assert "sehatsaathi_http_request_duration_ms_avg" in response.text
        assert response.headers["x-request-id"] != "bad id!"


def test_session_tokens_are_hashed_at_rest():
    with TestClient(app) as client:
        username = f"token{uuid4().hex[:8]}"
        account = client.post("/api/auth/register", json={"username": username, "password": "UniqueTokenPassword1"}).json()
        token = account["access_token"]
        with store.connect() as db:
            stored = [row["token"] for row in db.execute("SELECT token FROM sessions WHERE username=?", (username,))]
        assert hashlib.sha256(token.encode()).hexdigest() in stored
        assert token not in stored
        assert client.get("/api/documents", headers={"Authorization": f"Bearer {token}"}).status_code == 200


def test_synthetic_sample_workspace_load_is_idempotent():
    with TestClient(app) as client:
        username = f"sample{uuid4().hex[:8]}"
        account = client.post("/api/auth/register", json={"username": username, "password": "UniqueSamplePassword1"}).json()
        headers = {"Authorization": "Bearer " + account["access_token"]}
        first = client.post("/api/demo/sample-workspace", headers=headers)
        second = client.post("/api/demo/sample-workspace", headers=headers)
        assert first.status_code == 200 and first.json()["synthetic_only"] is True
        assert {row["id"] for row in first.json()["documents"]} == {row["id"] for row in second.json()["documents"]}
        assert {row["kind"] for row in client.get("/api/documents", headers=headers).json()} == {"bill", "policy"}


def test_public_demo_mode_blocks_custom_health_text_and_free_text_notes(monkeypatch):
    monkeypatch.setattr(api_module, "SYNTHETIC_ONLY", True)
    with TestClient(app) as client:
        username = f"public{uuid4().hex[:8]}"
        account = client.post("/api/auth/register", json={"username": username, "password": "UniquePublicModePassword1"}).json()
        headers = {"Authorization": "Bearer " + account["access_token"]}
        assert client.post("/api/bills/parse-text", headers=headers, json={"text": "Room | 100"}).status_code == 403
        assert client.post("/api/policies/retrieve", headers=headers, json={
            "question": "room rent", "clauses": [{"clause_id": "c1", "title": "Room rent", "text": "Limit applies", "page": 1}]
        }).status_code == 403
        assert client.post("/api/claims/checklist", headers=headers, json={"bill_text": "Invoice | 100"}).status_code == 403
        assert client.post("/api/bills/export.csv", headers=headers, json={"text": "Room | 100"}).status_code == 403
        assert client.post("/api/feedback", headers=headers, json={"rating": "helpful", "note": "Contains private details"}).status_code == 403
        assert client.post("/api/documents/upload", headers=headers, data={"kind": "bill"},
                           files={"file": ("bill.txt", b"Room | 100", "text/plain")}).status_code == 403
        sample = client.post("/api/demo/sample-workspace", headers=headers).json()
        bill_id = next(row["id"] for row in sample["documents"] if row["kind"] == "bill")
        analysis = client.post(f"/api/documents/{bill_id}/analyze", headers=headers).json()
        safe_rows = [dict(item) for item in analysis["items"]]
        unsafe_rows = [dict(item) for item in safe_rows]
        unsafe_rows[0]["description"] = "Real patient name and procedure"
        assert client.put(f"/api/analyses/{analysis['analysis_id']}/review", headers=headers,
                          json={"items": unsafe_rows}).status_code == 403
        safe_rows[0]["amount"] = "2600.00"
        assert client.put(f"/api/analyses/{analysis['analysis_id']}/review", headers=headers,
                          json={"items": safe_rows}).status_code == 200
        monkeypatch.setattr(api_module, "PUBLIC_AUTH_ATTEMPTS", deque([time.monotonic()] * 20))
        assert client.post("/api/auth/register", json={
            "username": f"limited{uuid4().hex[:8]}", "password": "UniqueLimitPassword123"
        }).status_code == 429


def test_postgres_connection_adapter_translates_placeholders_and_closes():
    from app.store import PostgresConnection

    class FakeConnection:
        def __init__(self):
            self.statement = None
            self.params = None
            self.closed = False

        def execute(self, statement, params):
            self.statement = statement
            self.params = params
            return "cursor"

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            return False

        def close(self):
            self.closed = True

    raw = FakeConnection()
    connection = PostgresConnection(raw)
    assert connection.execute("SELECT id FROM documents WHERE owner=? AND id=?", ("a", "b")) == "cursor"
    assert raw.statement == "SELECT id FROM documents WHERE owner=%s AND id=%s"
    assert raw.params == ("a", "b")
    with connection as db:
        assert db is connection
    assert raw.closed


def test_hosted_startup_refuses_ephemeral_sqlite_when_postgres_is_required(monkeypatch, capsys):
    monkeypatch.setenv("SEHATSAATHI_REQUIRE_POSTGRES", "true")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    assert serve.main() == 2
    assert "refusing ephemeral SQLite storage" in capsys.readouterr().err


def test_documents_are_isolated_between_accounts():
    with TestClient(app) as client:
        suffix = uuid4().hex[:8]
        sessions = []
        for username in (f"alpha{suffix}", f"beta{suffix}"):
            res = client.post("/api/auth/register", json={"username": username, "password": "UniqueIsolationPassword1"})
            assert res.status_code == 200
            sessions.append({"Authorization": "Bearer " + res.json()["access_token"]})
        upload = client.post("/api/documents/upload", headers=sessions[0], data={"kind": "bill"},
                             files={"file": ("private.txt", b"Room | 100", "text/plain")})
        doc_id = upload.json()["id"]
        assert client.get("/api/documents", headers=sessions[0]).json()
        assert client.get("/api/documents", headers=sessions[1]).json() == []
        assert client.delete(f"/api/documents/{doc_id}", headers=sessions[1]).status_code == 404


def test_account_deletion_revokes_session_and_clears_records():
    with TestClient(app) as client:
        username = f"remove{uuid4().hex[:8]}"
        account = client.post("/api/auth/register", json={"username": username, "password": "UniqueRemovePassword1"}).json()
        headers = {"Authorization": "Bearer " + account["access_token"]}
        upload = client.post("/api/documents/upload", headers=headers, data={"kind": "bill"},
                             files={"file": ("bill.txt", b"Room | 100", "text/plain")})
        assert upload.status_code == 200
        assert client.delete("/api/account", headers=headers).json()["deleted"]
        assert client.get("/api/documents", headers=headers).status_code == 401
