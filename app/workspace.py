"""Keep bundled examples separate from user uploaded records."""
from pathlib import Path

from app import store

SAMPLES = Path(__file__).resolve().parent.parent / "data" / "synthetic"


def require_mode(owner: str, requested: str):
    with store.connect() as db:
        row = db.execute("SELECT mode FROM workspace_modes WHERE owner=?", (owner,)).fetchone()
        if not row:
            docs = db.execute("SELECT title,content FROM documents WHERE owner=?", (owner,)).fetchall()
            modes = set()
            for doc in docs:
                name = doc["title"]
                if name in ("sample_bill.txt", "sample_policy.txt"):
                    expected = "[PAGE 1]\n" + (SAMPLES / name).read_text(encoding="utf-8")[:100000]
                    modes.add("sample" if doc["content"] == expected else "custom")
                else:
                    modes.add("custom")
            mode = next(iter(modes)) if len(modes) == 1 else "mixed" if modes else requested
            db.execute("INSERT INTO workspace_modes(owner,mode) VALUES(?,?) ON CONFLICT(owner) DO NOTHING", (owner, mode))
            row = db.execute("SELECT mode FROM workspace_modes WHERE owner=?", (owner,)).fetchone()
        if row["mode"] != requested:
            raise ValueError("Use a separate account for bundled examples and your own documents.")
