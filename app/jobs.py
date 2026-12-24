"""Durable, leased document jobs with private original files."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from uuid import uuid4

from app import store
from app.document_processing import page_text, structured


def stamp():
    return datetime.now(timezone.utc).isoformat()


class DuplicateUpload(Exception):
    pass


def enqueue(owner: str, kind: str, title: str, mime: str, content: bytes) -> str:
    digest = hashlib.sha256(content).hexdigest()
    doc_id = str(uuid4())
    try:
        with store.connect() as db:
            existing = db.execute("SELECT document_id FROM document_assets WHERE owner=? AND kind=? AND sha256=?",
                                  (owner, kind, digest)).fetchone()
            if existing:
                raise DuplicateUpload(existing["document_id"])
            db.execute("INSERT INTO documents(id,owner,kind,title,content) VALUES(?,?,?,?,?)",
                       (doc_id, owner, kind, title, ""))
            db.execute("INSERT INTO document_assets(document_id,owner,kind,sha256,media_type,content_bytes) VALUES(?,?,?,?,?,?)",
                       (doc_id, owner, kind, digest, mime, content))
            db.execute("INSERT INTO document_jobs(document_id,status,updated_at) VALUES(?,?,?)",
                       (doc_id, "queued", stamp()))
    except Exception as exc:
        if getattr(exc, "sqlstate", None) == "23505" or "UNIQUE constraint failed: document_assets" in str(exc):
            raise DuplicateUpload() from exc
        raise
    return doc_id


def get_job(owner: str, doc_id: str):
    with store.connect() as db:
        row = db.execute("SELECT j.* FROM document_jobs j JOIN documents d ON d.id=j.document_id "
                         "WHERE d.owner=? AND d.id=?", (owner, doc_id)).fetchone()
    if not row:
        return None
    return {"document_id": doc_id, "status": row["status"], "attempts": row["attempts"],
            "error_code": row["error_code"], "facts": json.loads(row["facts_json"]), "updated_at": row["updated_at"]}


def asset(owner: str, doc_id: str):
    with store.connect() as db:
        row = db.execute("SELECT a.content_bytes,a.media_type,d.title FROM document_assets a "
                         "JOIN documents d ON d.id=a.document_id WHERE d.owner=? AND d.id=?",
                         (owner, doc_id)).fetchone()
    return dict(row) if row else None


def retry(owner: str, doc_id: str) -> bool:
    with store.connect() as db:
        cursor = db.execute("UPDATE document_jobs SET status='queued',attempts=0,lease_until=0,lease_token='',"
                            "error_code='',updated_at=? WHERE document_id=? AND status='failed' AND "
                            "document_id IN (SELECT id FROM documents WHERE owner=?)", (stamp(), doc_id, owner))
    return cursor.rowcount > 0


def save_facts(owner: str, doc_id: str, fields: dict, lines: list[dict]) -> bool:
    job = get_job(owner, doc_id)
    if not job or job["status"] != "ready":
        return False
    facts = job["facts"]
    for key, value in fields.items():
        original = facts["fields"].get(key)
        if value is None or not value.strip():
            facts["fields"][key] = None
        elif original and original["value"] == value.strip():
            facts["fields"][key] = {**original, "verified": True}
        else:
            facts["fields"][key] = {"value": value.strip(), "page": None, "source": "User entry", "verified": True}
    old_lines = facts.get("lines", [])
    updated = []
    for index, line in enumerate(lines):
        prior = old_lines[index] if index < len(old_lines) else None
        if prior and prior["description"] == line["description"] and prior["amount"] == str(line["amount"]):
            updated.append({**prior, "verified": True})
        else:
            updated.append({"description": line["description"], "amount": str(line["amount"]), "page": None,
                            "source": "User entry", "verified": True})
    facts["lines"] = updated
    with store.connect() as db:
        cursor = db.execute("UPDATE document_jobs SET facts_json=?,updated_at=? WHERE document_id=? AND status='ready' "
                            "AND document_id IN (SELECT id FROM documents WHERE owner=?)",
                            (json.dumps(facts, ensure_ascii=False), stamp(), doc_id, owner))
    return cursor.rowcount > 0


def take_job():
    now, token = int(time.time()), str(uuid4())
    with store.connect() as db:
        db.execute("UPDATE document_jobs SET status='failed',error_code='processing_timeout',lease_token='',"
                   "updated_at=? WHERE status='running' AND lease_until<? AND attempts>=3", (stamp(), now))
        row = db.execute("SELECT document_id FROM document_jobs WHERE status='queued' OR "
                         "(status='running' AND lease_until<? AND attempts<3) ORDER BY updated_at LIMIT 1",
                         (now,)).fetchone()
    if not row:
        return None
    doc_id = row["document_id"]
    with store.connect() as db:
        cursor = db.execute("UPDATE document_jobs SET status='running',attempts=attempts+1,lease_until=?,"
                            "lease_token=?,updated_at=? WHERE document_id=? AND (status='queued' OR "
                            "(status='running' AND lease_until<? AND attempts<3))",
                            (now + 180, token, stamp(), doc_id, now))
        if not cursor.rowcount:
            return None
        row = db.execute("SELECT a.content_bytes,a.media_type,a.kind,a.owner FROM document_assets a WHERE a.document_id=?",
                         (doc_id,)).fetchone()
    return (doc_id, token, dict(row)) if row else None


def process_one() -> bool:
    job = take_job()
    if not job:
        return False
    doc_id, token, asset_row = job
    error, facts, text = "", None, ""
    try:
        result = subprocess.run([sys.executable, "-m", "app.ocr_runner", asset_row["media_type"]],
                                input=bytes(asset_row["content_bytes"]), capture_output=True, timeout=150, check=True)
        payload = json.loads(result.stdout)
        if "error" in payload:
            error = payload["error"]
        else:
            pages = payload["pages"]
            facts, text = structured(pages, asset_row["kind"]), page_text(pages)
    except subprocess.TimeoutExpired:
        error = "processing_timeout"
    except Exception:
        error = "extraction_failed"
    with store.connect() as db:
        cursor = db.execute("UPDATE document_jobs SET status=?,error_code=?,facts_json=?,lease_until=0,lease_token='',"
                            "updated_at=? WHERE document_id=? AND lease_token=?",
                            ("failed" if error else "ready", error, json.dumps(facts or {}, ensure_ascii=False),
                             stamp(), doc_id, token))
        if cursor.rowcount and not error:
            db.execute("UPDATE documents SET content=? WHERE id=?", (text, doc_id))
    if not error and asset_row["kind"] == "policy":
        from app.retrieval import ensure_index
        ensure_index(asset_row["owner"], doc_id)
    return True


def worker(stop: threading.Event):
    while not stop.is_set():
        try:
            worked = process_one()
        except Exception:
            # Do not log document content or database exception parameters.
            worked = False
        if not worked:
            stop.wait(2)


def start_worker():
    stop = threading.Event()
    if os.getenv("SEHATSAATHI_WORKER_ENABLED", "true").lower() not in {"false", "0", "no"}:
        threading.Thread(target=worker, args=(stop,), daemon=True, name="document-worker").start()
    return stop
