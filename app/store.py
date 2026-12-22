"""Small SQLite store for the local synthetic demonstration."""
import json
import hashlib
import os
from datetime import datetime, timedelta, timezone
import sqlite3
from pathlib import Path
from uuid import uuid4

DB_PATH = Path(os.getenv("SEHATSAATHI_DB", "data/sehatsaathi.sqlite3"))


def connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH, timeout=10)
    db.execute("PRAGMA foreign_keys = ON")
    db.execute("PRAGMA busy_timeout = 10000")
    db.row_factory = sqlite3.Row
    return db


def init_db() -> None:
    with connect() as db:
        db.execute("PRAGMA journal_mode = WAL")
        db.execute("PRAGMA synchronous = NORMAL")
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
        CREATE TABLE IF NOT EXISTS users (
          username TEXT PRIMARY KEY, password_hash TEXT NOT NULL, salt TEXT NOT NULL,
          created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS sessions (
          token TEXT PRIMARY KEY, username TEXT NOT NULL REFERENCES users(username) ON DELETE CASCADE,
          expires_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS documents_owner_created ON documents(owner, created_at DESC);
        CREATE INDEX IF NOT EXISTS analyses_owner_created ON analyses(owner, created_at DESC);
        CREATE INDEX IF NOT EXISTS feedback_owner_created ON feedback(owner, created_at DESC);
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


def update_analysis(owner: str, analysis_id: str, result: dict) -> bool:
    with connect() as db:
        cursor = db.execute("UPDATE analyses SET result_json=? WHERE owner=? AND id=?",
                            (json.dumps(result, ensure_ascii=False), owner, analysis_id))
    return cursor.rowcount > 0


def save_feedback(owner: str, analysis_id: str | None, rating: str, note: str) -> str:
    feedback_id = str(uuid4())
    with connect() as db:
        db.execute("INSERT INTO feedback(id,owner,analysis_id,rating,note) VALUES(?,?,?,?,?)",
                   (feedback_id, owner, analysis_id, rating, note))
    return feedback_id


def add_user(username: str, password_hash: str, salt: str) -> bool:
    try:
        with connect() as db:
            db.execute("INSERT INTO users(username,password_hash,salt) VALUES(?,?,?)", (username, password_hash, salt))
        return True
    except sqlite3.IntegrityError:
        return False


def get_user(username: str):
    with connect() as db:
        row = db.execute("SELECT username,password_hash,salt FROM users WHERE username=?", (username,)).fetchone()
    return dict(row) if row else None


def create_session(username: str, token: str) -> str:
    expires = (datetime.now(timezone.utc) + timedelta(hours=12)).isoformat()
    token_digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
    with connect() as db:
        db.execute("INSERT INTO sessions(token,username,expires_at) VALUES(?,?,?)", (token_digest, username, expires))
    return expires


def session_owner(token: str):
    token_digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
    with connect() as db:
        row = db.execute("SELECT username,expires_at FROM sessions WHERE token=?", (token_digest,)).fetchone()
    if not row:
        return None
    if datetime.fromisoformat(row["expires_at"]) <= datetime.now(timezone.utc):
        with connect() as db:
            db.execute("DELETE FROM sessions WHERE token=?", (token_digest,))
        return None
    return row["username"]


def delete_session(token: str) -> None:
    token_digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
    with connect() as db:
        db.execute("DELETE FROM sessions WHERE token=?", (token_digest,))


def list_feedback(owner: str):
    with connect() as db:
        rows = db.execute("SELECT id,analysis_id,rating,note,created_at FROM feedback WHERE owner=? ORDER BY created_at DESC LIMIT 100", (owner,)).fetchall()
    return [dict(row) for row in rows]


def delete_account(owner: str) -> None:
    with connect() as db:
        db.execute("DELETE FROM feedback WHERE owner=?", (owner,))
        db.execute("DELETE FROM analyses WHERE owner=?", (owner,))
        db.execute("DELETE FROM documents WHERE owner=?", (owner,))
        db.execute("DELETE FROM sessions WHERE username=?", (owner,))
        db.execute("DELETE FROM users WHERE username=?", (owner,))
