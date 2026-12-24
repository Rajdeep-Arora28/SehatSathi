"""Persistent claim preparation and expense summaries.

Claim statuses are reported by the user. Nothing here submits a claim or
determines insurance coverage.
"""
from __future__ import annotations

import json
import re
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from uuid import uuid4

from app import store

CLAIM_TYPES = ("cashless", "reimbursement")
CLAIM_STATUSES = ("draft", "preparing", "submitted", "completed", "closed")

# These are suggestions, not a universal list of insurer requirements.
COMMON_ITEMS = (
    ("Policy copy", ("policy copy", "policy schedule")),
    ("Hospital bill", ("hospital bill", "itemised bill", "itemized bill", "final bill")),
    ("Discharge summary", ("discharge summary",)),
    ("Prescriptions", ("prescription",)),
    ("Investigation reports", ("investigation report", "lab report", "test report")),
    ("Payment receipts", ("payment receipt", "paid receipt")),
    ("Claim form", ("claim form",)),
)
TYPE_ITEMS = {
    "cashless": (("Preauthorisation form", ("preauthorisation", "pre-authorization", "preauthorization")),),
    "reimbursement": (("Pharmacy bills", ("pharmacy bill", "medicine bill")),),
}


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _policy_page(text: str, terms: tuple[str, ...]) -> int | None:
    page = 1
    for line in text.splitlines():
        marker = re.search(r"\[PAGE\s+(\d+)\]", line, re.I)
        if marker:
            page = int(marker.group(1))
        if any(term in line.casefold() for term in terms):
            return page
    return None


def create_claim(owner: str, claim_type: str, bill_id: str | None, policy_id: str | None) -> dict:
    policy = store.get_document(owner, policy_id) if policy_id else None
    bill = store.get_document(owner, bill_id) if bill_id else None
    if policy_id and (not policy or policy["kind"] != "policy"):
        raise ValueError("Policy not found.")
    if bill_id and (not bill or bill["kind"] != "bill"):
        raise ValueError("Bill not found.")
    claim_id, stamp = str(uuid4()), now()
    with store.connect() as db:
        db.execute("INSERT INTO claims(id,owner,claim_type,status,bill_id,policy_id,notes,created_at,updated_at) "
                   "VALUES(?,?,?,?,?,?,?,?,?)", (claim_id, owner, claim_type, "draft", bill_id, policy_id, "", stamp, stamp))
        common = tuple(item for item in COMMON_ITEMS if claim_type != "cashless" or item[0] != "Payment receipts")
        for position, (label, terms) in enumerate(common + TYPE_ITEMS.get(claim_type, ())):
            page = _policy_page(policy["content"], terms) if policy else None
            source = f"Policy text, page {page} (mention only)" if page else "Common preparation item; confirm with insurer"
            db.execute("INSERT INTO claim_items(id,claim_id,label,source,completed,position) VALUES(?,?,?,?,?,?)",
                       (str(uuid4()), claim_id, label, source, 0, position))
    return get_claim(owner, claim_id)


def get_claim(owner: str, claim_id: str) -> dict | None:
    with store.connect() as db:
        row = db.execute("SELECT * FROM claims WHERE owner=? AND id=?", (owner, claim_id)).fetchone()
        if not row:
            return None
        items = db.execute("SELECT id,label,source,completed,position FROM claim_items WHERE claim_id=? ORDER BY position",
                           (claim_id,)).fetchall()
    return {**dict(row), "items": [{**dict(item), "completed": bool(item["completed"])} for item in items]}


def list_claims(owner: str) -> list[dict]:
    with store.connect() as db:
        rows = db.execute("SELECT id,claim_type,status,bill_id,policy_id,created_at,updated_at FROM claims "
                          "WHERE owner=? ORDER BY updated_at DESC", (owner,)).fetchall()
    return [dict(row) for row in rows]


def update_claim(owner: str, claim_id: str, status: str, notes: str, items: list[dict]) -> bool:
    existing = get_claim(owner, claim_id)
    if not existing:
        return False
    valid = {item["id"] for item in existing["items"]}
    supplied = [item["id"] for item in items]
    if len(set(supplied)) != len(supplied) or not set(supplied) <= valid:
        raise ValueError("Checklist item does not belong to this claim.")
    with store.connect() as db:
        db.execute("UPDATE claims SET status=?,notes=?,updated_at=? WHERE owner=? AND id=?",
                   (status, notes, now(), owner, claim_id))
        for item in items:
            db.execute("UPDATE claim_items SET completed=? WHERE claim_id=? AND id=?",
                       (int(item["completed"]), claim_id, item["id"]))
    return True


def delete_claim(owner: str, claim_id: str) -> bool:
    with store.connect() as db:
        from app.assistant import purge_references
        if db.execute("SELECT 1 FROM claims WHERE owner=? AND id=?", (owner, claim_id)).fetchone():
            purge_references(db, owner, claim_id)
        cursor = db.execute("DELETE FROM claims WHERE owner=? AND id=?", (owner, claim_id))
        return cursor.rowcount > 0


def get_preferences(owner: str) -> dict:
    with store.connect() as db:
        row = db.execute("SELECT language FROM preferences WHERE owner=?", (owner,)).fetchone()
    return {"language": row["language"] if row else "English"}


def set_preferences(owner: str, language: str) -> dict:
    with store.connect() as db:
        db.execute("INSERT INTO preferences(owner,language) VALUES(?,?) "
                   "ON CONFLICT(owner) DO UPDATE SET language=excluded.language", (owner, language))
    return {"language": language}


def expense_summary(owner: str) -> dict:
    """Count each bill once, using its newest saved, user-reviewed analysis."""
    with store.connect() as db:
        rows = db.execute("SELECT a.id,a.document_id,a.result_json,a.created_at,j.facts_json,f.id AS family_id,f.name AS family_name "
                          "FROM analyses a "
                          "LEFT JOIN document_jobs j ON j.document_id=a.document_id "
                          "LEFT JOIN document_family df ON df.document_id=a.document_id "
                          "LEFT JOIN family_members f ON f.id=df.member_id WHERE a.owner=? "
                          "ORDER BY a.created_at DESC,a.id DESC", (owner,)).fetchall()
        policies = db.execute("SELECT d.id,d.title,j.facts_json FROM documents d JOIN document_jobs j "
                              "ON j.document_id=d.id WHERE d.owner=? AND d.kind='policy' AND j.status='ready'",
                              (owner,)).fetchall()
    seen, categories, months = set(), defaultdict(Decimal), defaultdict(Decimal)
    hospitals, invoice_months, family = defaultdict(Decimal), defaultdict(Decimal), defaultdict(Decimal)
    paid = {"patient": Decimal(0), "insurer": Decimal(0)}
    payment_bills = 0
    from app.bill_checks import amount as field_amount

    def verified(fields, key):
        value = fields.get(key)
        return value if value and value.get("verified") and value.get("page") else None
    total = Decimal("0")
    for row in rows:
        if not row["document_id"] or row["document_id"] in seen:
            continue
        result = json.loads(row["result_json"])
        if not result.get("reviewed_by_user"):
            continue
        seen.add(row["document_id"])
        stamp = str(row["created_at"])
        month = stamp[:7]
        bill_total = Decimal(0)
        for item in result.get("items", []):
            try:
                amount = Decimal(str(item["amount"]))
            except (KeyError, InvalidOperation, ValueError):
                continue
            if not amount.is_finite() or amount < 0:
                continue
            total += amount
            bill_total += amount
            categories[item.get("category", "Other")] += amount
            months[month] += amount
        fields = json.loads(row["facts_json"] or "{}").get("fields", {})
        if row["family_name"]:
            family[(row["family_id"], row["family_name"])] += bill_total
        hospital = verified(fields, "hospital_name")
        if hospital:
            hospitals[hospital["value"]] += bill_total
        date_field = verified(fields, "invoice_date")
        if date_field:
            for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
                try:
                    date = datetime.strptime(date_field["value"], fmt)
                    invoice_months[date.strftime("%Y-%m")] += bill_total
                    break
                except ValueError:
                    pass
        patient = field_amount(verified(fields, "patient_paid"))
        insurer = field_amount(verified(fields, "insurer_paid"))
        if patient is not None and insurer is not None:
            payment_bills += 1
            paid["patient"] += patient
            paid["insurer"] += insurer
    claims = list_claims(owner)
    verified_policies = []
    for policy in policies:
        field = verified(json.loads(policy["facts_json"]).get("fields", {}), "sum_insured")
        if field and field_amount(field) is not None:
            verified_policies.append({"title": policy["title"], "sum_insured": str(field_amount(field))})
    return {
        "reviewed_bills": len(seen), "total_inr": str(total.quantize(Decimal("0.01"))),
        "by_category": [{"category": key, "amount": str(value)} for key, value in sorted(categories.items())],
        "by_review_month": [{"month": key, "amount": str(value)} for key, value in sorted(months.items())],
        "by_hospital": [{"hospital": key, "amount": str(value)} for key, value in sorted(hospitals.items())],
        "by_family": [{"member_id": key[0], "member": key[1], "amount": str(value)} for key, value in sorted(family.items())],
        "by_invoice_month": [{"month": key, "amount": str(value)} for key, value in sorted(invoice_months.items())],
        "recorded_payments": {key: str(value) for key, value in paid.items()},
        "payment_bills": payment_bills,
        "verified_policies": verified_policies,
        "claims_by_status": {status: sum(c["status"] == status for c in claims) for status in CLAIM_STATUSES},
    }
