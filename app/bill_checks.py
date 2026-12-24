"""Deterministic checks against stated bill amounts, with explicit missing inputs."""
from decimal import Decimal, InvalidOperation
import re

from app import jobs, store
from app.document_processing import structured


def amount(field):
    if not field:
        return None
    value = field.get("value", "").replace("₹", "").replace(",", "").strip()
    value = re.sub(r"^INR\s*", "", value, flags=re.I)
    if not re.fullmatch(r"\d{1,10}(?:\.\d{1,2})?", value):
        return None
    return Decimal(value)


def checks(owner: str, document_id: str, items: list[dict]):
    job = jobs.get_job(owner, document_id)
    if job and job["status"] == "ready":
        fields = job["facts"].get("fields", {})
    else:
        doc = store.get_document(owner, document_id)
        fields = structured([{"page": 1, "text": doc["content"] if doc else "", "ocr_min_score": None}], "bill")["fields"]
    values = {key: amount(fields.get(key)) for key in ("subtotal", "tax", "discount", "total", "amount_paid", "outstanding")}
    item_total = sum((Decimal(str(i["amount"])) for i in items), Decimal(0))
    results = []

    def check(code, expected, stated):
        results.append({"code": code, "status": "match" if expected == stated else "review",
                        "calculated": str(expected), "stated": str(stated)})

    if values["subtotal"] is not None:
        check("subtotal", item_total, values["subtotal"])
    else:
        results.append({"code": "subtotal", "status": "unknown"})
    if all(values[key] is not None for key in ("subtotal", "tax", "discount", "total")):
        check("final", values["subtotal"] + values["tax"] - values["discount"], values["total"])
    else:
        results.append({"code": "final", "status": "unknown"})
    if all(values[key] is not None for key in ("amount_paid", "outstanding", "total")):
        check("balance", values["amount_paid"] + values["outstanding"], values["total"])
    else:
        results.append({"code": "balance", "status": "unknown"})
    if len(items) >= 3 and item_total > 0:
        largest = max(items, key=lambda i: Decimal(str(i["amount"])))
        share = Decimal(str(largest["amount"])) / item_total
        if share >= Decimal("0.60"):
            results.append({"code": "concentration", "status": "review", "description": largest["description"],
                            "share_percent": str((share * 100).quantize(Decimal("0.1")))})
    return results
