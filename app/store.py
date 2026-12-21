"""Small SQLite store for the local synthetic demonstration."""
import json
import os
import sqlite3
from pathlib import Path
from uuid import uuid4

DB_PATH = Path(os.getenv("SEHATSAATHI_DB", "data/sehatsaathi.sqlite3"))


def connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    return db


def init_db() -> None:
    with connect() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS documents (
          id TEXT PRIMARY KEY, owner TEXT NOT NULL, kind TEXT NOT NULL,
          title TEXT NOT NULL, content TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS analyses (
          id TEXT PRIMARY KEY, owner TEXT NOT NULL, document_id TEXT,
          result_json TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS feedback (
          id TEXT PRIMARY KEY, owner TEXT NOT NULL, analysis_id TEXT,
          rating TEXT NOT NULL, note TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        """)


def save_document(owner: str, kind: str, title: str, content: str) -> str:
    doc_id = str(uuid4())
    with connect() as db:
        db.execute("INSERT INTO documents(id,owner,kind,title,content) VALUES(?,?,?,?,?)",
                   (doc_id, owner, kind, title, content))
    return doc_id


def list_documents(owner: str, kind: str | None = None):
    with connect() as db:
        if kind:
            rows = db.execute("SELECT id,kind,title,created_at FROM documents WHERE owner=? AND kind=? ORDER BY created_at DESC", (owner, kind)).fetchall()
        else:
            rows = db.execute("SELECT id,kind,title,created_at FROM documents WHERE owner=? ORDER BY created_at DESC", (owner,)).fetchall()
    return [dict(r) for r in rows]


def get_document(owner: str, doc_id: str):
    with connect() as db:
        row = db.execute("SELECT * FROM documents WHERE owner=? AND id=?", (owner, doc_id)).fetchone()
    return dict(row) if row else None


def save_analysis(owner: str, document_id: str | None, result: dict) -> str:
    analysis_id = str(uuid4())
    with connect() as db:
        db.execute("INSERT INTO analyses(id,owner,document_id,result_json) VALUES(?,?,?,?)",
                   (analysis_id, owner, document_id, json.dumps(result, ensure_ascii=False)))
    return analysis_id


def list_analyses(owner: str):
    with connect() as db:
        rows = db.execute("SELECT * FROM analyses WHERE owner=? ORDER BY created_at DESC LIMIT 30", (owner,)).fetchall()
    return [{**dict(r), "result": json.loads(r["result_json"])} for r in rows]


def save_feedback(owner: str, analysis_id: str | None, rating: str, note: str) -> str:
    feedback_id = str(uuid4())
    with connect() as db:
        db.execute("INSERT INTO feedback(id,owner,analysis_id,rating,note) VALUES(?,?,?,?,?)",
                   (feedback_id, owner, analysis_id, rating, note))
    return feedback_id
