import io

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw, ImageFont
import pytest

from app import jobs, store
from app.api import app
from app.document_processing import structured


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DATABASE_URL", "")
    monkeypatch.setattr(store, "DB_PATH", tmp_path / "processing.sqlite3")
    monkeypatch.setenv("SEHATSAATHI_WORKER_ENABLED", "false")
    with TestClient(app) as client:
        yield client


def auth(client, name):
    response = client.post("/api/auth/register", json={"username": name, "password": "TestPassword123!"})
    return {"Authorization": "Bearer " + response.json()["access_token"]}


def image_bill():
    image = Image.new("RGB", (1000, 350), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=40)
    draw.text((40, 35), "Hospital name: Sample Hospital", fill="black", font=font)
    draw.text((40, 110), "Room charge | 2500", fill="black", font=font)
    draw.text((40, 185), "Blood test | 850", fill="black", font=font)
    out = io.BytesIO()
    image.save(out, format="PNG")
    return out.getvalue()


def test_local_ocr_queue_review_and_private_original(client):
    alice, bob = auth(client, "alice"), auth(client, "bob")
    content = image_bill()
    def upload(headers):
        return client.post("/api/processing/upload", headers=headers, data={"kind": "bill"},
                           files={"file": ("bill.png", content, "image/png")})
    response = upload(alice)
    assert response.status_code == 202
    doc = response.json()["document_id"]
    assert upload(alice).status_code == 409
    assert client.get(f"/api/processing/{doc}/original", headers=bob).status_code == 404
    assert client.get(f"/api/processing/{doc}/original", headers=alice).content == content
    assert client.get(f"/api/processing/{doc}", headers=alice).json()["status"] == "queued"
    assert jobs.process_one()
    result = client.get(f"/api/processing/{doc}", headers=alice).json()
    assert result["status"] == "ready", result
    assert len(result["facts"]["lines"]) >= 2, result
    assert client.get(f"/api/processing/{doc}", headers=bob).status_code == 404
    review = client.put(f"/api/processing/{doc}/review", headers=alice, json={
        "fields": {"hospital_name": "Sample Hospital"},
        "lines": [{"description": "Room charge", "amount": "2500.00"}]})
    assert review.status_code == 200
    analysis = client.post(f"/api/documents/{doc}/analyze", headers=alice)
    assert analysis.status_code == 200 and analysis.json()["total"] == "2500.00"
    assert client.delete(f"/api/documents/{doc}", headers=alice).status_code == 200
    assert client.get(f"/api/processing/{doc}/original", headers=alice).status_code == 404


def test_reject_invalid_file_and_unknown_fields(client):
    alice = auth(client, "alice")
    response = client.post("/api/processing/upload", headers=alice, data={"kind": "policy"},
                           files={"file": ("policy.pdf", b"not a PDF", "application/pdf")})
    assert response.status_code == 415
    assert structured([{"page": 2, "text": "Sum insured: INR 500000", "ocr_min_score": None}], "policy")["fields"]["sum_insured"]["page"] == 2


def test_corrupt_pdf_fails_and_can_be_retried(client):
    alice = auth(client, "alice")
    response = client.post("/api/processing/upload", headers=alice, data={"kind": "policy"},
                           files={"file": ("bad.pdf", b"%PDF-1.7\ncorrupt", "application/pdf")})
    doc = response.json()["document_id"]
    assert jobs.process_one()
    assert client.get(f"/api/processing/{doc}", headers=alice).json()["status"] == "failed"
    assert client.post(f"/api/processing/{doc}/retry", headers=alice).status_code == 202
    assert client.get(f"/api/processing/{doc}", headers=alice).json()["status"] == "queued"
