"""Minimal operational audit events. Never store request bodies or raw URLs."""
from datetime import datetime, timezone
from uuid import uuid4

from app import store


def owner_from_header(header):
    if header and header.startswith("Bearer "):
        return store.session_owner(header.removeprefix("Bearer ").strip())
    return None


def record(owner, method, route, status, request_id):
    if route == "/api/account" and method == "DELETE" and status < 300:
        owner = None
    with store.connect() as db:
        # A concurrently deleted account must not prevent recording the event.
        if owner and not db.execute("SELECT 1 FROM users WHERE username=?", (owner,)).fetchone():
            owner = None
        db.execute("INSERT INTO audit_events(id,owner,action,status,request_id,created_at) VALUES(?,?,?,?,?,?)",
                   (str(uuid4()), owner, method + " " + route, status, request_id,
                    datetime.now(timezone.utc).isoformat()))


def history(owner):
    with store.connect() as db:
        rows = db.execute("SELECT action,status,created_at FROM audit_events WHERE owner=? "
                          "ORDER BY created_at DESC LIMIT 50", (owner,)).fetchall()
    return [dict(row) for row in rows]
