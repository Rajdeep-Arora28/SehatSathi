"""Page-aware local vector retrieval. Vectors encode words, not semantic model embeddings."""
from __future__ import annotations

import hashlib
import json
import math
import re
from collections import Counter
from uuid import NAMESPACE_URL, uuid5

from app import store

DIMENSIONS = 512
STOP = set("a an and are as at be by for from in is it my of on or the to what which with does do me".split())
CONCEPTS = {
    "room": ("room", "rent", "कमरा", "कमरे"), "icu": ("icu", "आईसीयू"),
    "copay": ("copay", "copayment", "co-payment", "सहभुगतान", "भुगतान"),
    "waiting": ("waiting", "wait", "प्रतीक्षा"), "exclusion": ("exclusion", "excluded", "exclusions", "अपवाद"),
    "claim": ("claim", "claims", "दावा", "दावे"), "medicine": ("medicine", "medicines", "दवा", "दवाएं"),
    "documents": ("document", "documents", "दस्तावेज़"), "limit": ("limit", "limits", "सीमा"),
}


def tokens(text: str) -> list[str]:
    words = [w for w in re.findall(r"[^\W_]+(?:[-][^\W_]+)*", text.casefold(), re.UNICODE)
             if w not in STOP and len(w) > 1]
    result = list(words)
    for concept, aliases in CONCEPTS.items():
        if any(alias in text.casefold() for alias in aliases):
            result.append("concept:" + concept)
    return result


def vector(text: str) -> list[list[float]]:
    counts = Counter(tokens(text))
    buckets = Counter()
    for word, count in counts.items():
        digest = hashlib.sha256(word.encode()).digest()
        bucket = int.from_bytes(digest[:4], "big") % DIMENSIONS
        buckets[bucket] += (1 if digest[4] & 1 else -1) * (1 + math.log(count))
    norm = math.sqrt(sum(v * v for v in buckets.values())) or 1
    return [[k, v / norm] for k, v in sorted(buckets.items()) if v]


def similarity(left, right) -> float:
    lookup = dict(left)
    return sum(lookup.get(k, 0) * v for k, v in right)


def chunks(text: str):
    parts = re.findall(r"\[PAGE (\d+)\]\s*(.*?)(?=\[PAGE \d+\]|\Z)", text, re.S)
    if not parts:
        parts = [("1", text)]
    for page, content in parts:
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n|(?<=[.!?])\s+", content) if p.strip()]
        for paragraph in paragraphs:
            for start in range(0, len(paragraph), 600):
                piece = paragraph[start:start + 700].strip()
                if piece:
                    yield int(page), piece.splitlines()[0][:70], piece
                if start + 700 >= len(paragraph):
                    break


def ensure_index(owner: str, doc_id: str):
    doc = store.get_document(owner, doc_id)
    if not doc or doc["kind"] != "policy" or not doc["content"]:
        return
    digest = hashlib.sha256(doc["content"].encode()).hexdigest()
    with store.connect() as db:
        existing = db.execute("SELECT source_hash FROM policy_chunks WHERE document_id=? LIMIT 1", (doc_id,)).fetchone()
        if existing and existing["source_hash"] == digest:
            return
        db.execute("DELETE FROM policy_chunks WHERE document_id=?", (doc_id,))
        for index, (page, section, text) in enumerate(chunks(doc["content"])):
            chunk_id = str(uuid5(NAMESPACE_URL, f"sehatsaathi:{doc_id}:{digest}:{index}"))
            db.execute("INSERT INTO policy_chunks(id,document_id,page,section,content,vector_json,source_hash) "
                       "VALUES(?,?,?,?,?,?,?) ON CONFLICT(id) DO NOTHING",
                       (chunk_id, doc_id, page, section, text, json.dumps(vector(text)), digest))


def load_index(owner: str, doc_ids: list[str]) -> list[dict]:
    entries = []
    for doc_id in dict.fromkeys(doc_ids):
        ensure_index(owner, doc_id)
        with store.connect() as db:
            rows = db.execute("SELECT c.*,d.title FROM policy_chunks c JOIN documents d ON d.id=c.document_id "
                              "WHERE d.owner=? AND d.id=? AND d.kind='policy'", (owner, doc_id)).fetchall()
        for row in rows:
            entries.append({"source": {"id": row["id"], "document_id": doc_id, "title": row["title"], "page": row["page"],
                                      "section": row["section"], "text": row["content"]},
                            "vector": json.loads(row["vector_json"]), "tokens": set(tokens(row["content"]))})
    from app import semantic
    semantic.attach(entries)
    return entries


def rank(entries: list[dict], question: str, limit: int = 5, semantic_query=None) -> list[dict]:
    query_vector, query_tokens = vector(question), set(tokens(question))
    from app import semantic
    if semantic_query is None and entries and "semantic" in entries[0]:
        semantic_query = semantic.encode([question], query=True)[0]
    ranked = []
    for entry in entries:
        score = similarity(query_vector, entry["vector"]) if query_tokens.intersection(entry["tokens"]) else 0
        if semantic_query is not None:
            semantic_score = semantic.score(semantic_query, entry["semantic"])
            if semantic_score >= 0.45:
                score = max(score, 0.75 * semantic_score + 0.25 * score)
        if score > 0:
            ranked.append({**entry["source"], "score": round(score, 4)})
    return sorted(ranked, key=lambda r: (-r["score"], r["id"]))[:limit]


def retrieve(owner: str, doc_ids: list[str], question: str, limit: int = 5) -> list[dict]:
    return rank(load_index(owner, doc_ids), question, limit)
