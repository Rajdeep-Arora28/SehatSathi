"""In-app reminders derived from saved, verified records."""
from datetime import date, datetime

from app import product, store


def reminders(owner):
    result = []
    for claim in product.list_claims(owner):
        if claim["status"] in ("draft", "preparing"):
            detail = product.get_claim(owner, claim["id"])
            remaining = sum(not i["completed"] for i in detail["items"])
            if remaining:
                result.append({"key": f"claim:{claim['id']}:{remaining}", "kind": "claim",
                               "reference": claim["id"], "count": remaining})
    with store.connect() as db:
        rows = db.execute("SELECT j.document_id,j.facts_json FROM document_jobs j JOIN documents d "
                          "ON d.id=j.document_id WHERE d.owner=? AND d.kind='policy' AND j.status='ready'",
                          (owner,)).fetchall()
        seen = {r["notification_key"] for r in db.execute(
            "SELECT notification_key FROM notification_reads WHERE owner=?", (owner,)).fetchall()}
    import json
    for row in rows:
        field = json.loads(row["facts_json"]).get("fields", {}).get("expiry_date")
        if not field or not field.get("verified"):
            continue
        expiry = None
        for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
            try:
                expiry = datetime.strptime(field["value"], fmt).date()
                break
            except ValueError:
                pass
        if expiry and 0 <= (expiry - date.today()).days <= 30:
            result.append({"key": f"renewal:{row['document_id']}:{expiry}", "kind": "renewal",
                           "reference": row["document_id"], "date": expiry.isoformat()})
    return [{**r, "read": r["key"] in seen} for r in result]


def mark_read(owner, key):
    if not any(r["key"] == key for r in reminders(owner)):
        return False
    with store.connect() as db:
        db.execute("INSERT INTO notification_reads(owner,notification_key) VALUES(?,?) "
                   "ON CONFLICT(owner,notification_key) DO NOTHING", (owner, key))
    return True
