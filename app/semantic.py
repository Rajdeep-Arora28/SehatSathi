"""Optional local-only sentence embeddings. No model is downloaded at runtime."""
import hashlib
import json
import os
from functools import lru_cache
from pathlib import Path
from threading import Lock

from app import store

LOCK = Lock()


class SemanticUnavailable(Exception):
    pass


def configured():
    return bool(os.getenv("SEHATSAATHI_EMBEDDING_PATH", "").strip())


def model_key():
    version = os.getenv("SEHATSAATHI_EMBEDDING_VERSION", "").strip()
    if not version:
        raise SemanticUnavailable("A local embedding model version is required.")
    parts = [version, os.getenv("SEHATSAATHI_EMBEDDING_QUERY_PREFIX", ""),
             os.getenv("SEHATSAATHI_EMBEDDING_PASSAGE_PREFIX", "")]
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()


@lru_cache(maxsize=1)
def model():
    path = Path(os.getenv("SEHATSAATHI_EMBEDDING_PATH", ""))
    if not path.is_dir():
        raise SemanticUnavailable("Local embedding model directory is unavailable.")
    try:
        from sentence_transformers import SentenceTransformer
        return SentenceTransformer(str(path), device="cpu", local_files_only=True, trust_remote_code=False)
    except Exception as exc:
        raise SemanticUnavailable("Local embedding model could not be loaded.") from exc


def encode(texts, *, query=False):
    prefix = os.getenv("SEHATSAATHI_EMBEDDING_QUERY_PREFIX" if query else "SEHATSAATHI_EMBEDDING_PASSAGE_PREFIX", "")
    try:
        with LOCK:
            values = model().encode([prefix + text for text in texts], normalize_embeddings=True,
                                    show_progress_bar=False, convert_to_numpy=True)
        return [v.tolist() for v in values]
    except SemanticUnavailable:
        raise
    except Exception as exc:
        raise SemanticUnavailable("Local embedding generation failed.") from exc


def attach(entries):
    if not configured() or not entries:
        return
    key = model_key()
    missing = []
    cached = {}
    ids = [entry["source"]["id"] for entry in entries]
    with store.connect() as db:
        for offset in range(0, len(ids), 250):
            batch = ids[offset:offset + 250]
            placeholders = ",".join("?" for _ in batch)
            rows = db.execute("SELECT chunk_id,vector_json FROM policy_vectors WHERE model_key=? AND chunk_id IN (" +
                              placeholders + ")", (key, *batch)).fetchall()
            cached.update({row["chunk_id"]: json.loads(row["vector_json"]) for row in rows})
    for entry in entries:
        if entry["source"]["id"] in cached:
            entry["semantic"] = cached[entry["source"]["id"]]
        else:
            missing.append(entry)
    for offset in range(0, len(missing), 32):
        batch = missing[offset:offset + 32]
        vectors = encode([entry["source"]["text"] for entry in batch])
        if len(vectors) != len(batch):
            raise SemanticUnavailable("Invalid embedding count.")
        with store.connect() as db:
            for entry, vector in zip(batch, vectors):
                entry["semantic"] = vector
                db.execute("INSERT INTO policy_vectors(chunk_id,model_key,vector_json) VALUES(?,?,?) "
                           "ON CONFLICT(chunk_id,model_key) DO NOTHING",
                           (entry["source"]["id"], key, json.dumps(vector)))


def score(left, right):
    return sum(a * b for a, b in zip(left, right)) if len(left) == len(right) else 0.0
