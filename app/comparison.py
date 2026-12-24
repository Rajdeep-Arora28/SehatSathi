"""Evidence links and explicitly conditional calculations for a reviewed bill."""
import json
import re
from decimal import Decimal, ROUND_HALF_UP

from app import jobs, retrieval, store

WORDS = {
    "exclusion wording": ("exclud", "not covered", "not payable"),
    "waiting period wording": ("waiting period", "wait period"),
    "limit wording": ("sub-limit", "sublimit", "limit", "maximum"),
    "conditional wording": ("subject to", "condition", "co-pay", "deductible"),
}


def reviewed_bill(owner: str, bill_id: str):
    doc = store.get_document(owner, bill_id)
    if not doc or doc["kind"] != "bill":
        raise LookupError("Bill not found.")
    with store.connect() as db:
        rows = db.execute("SELECT id,result_json FROM analyses WHERE owner=? AND document_id=? "
                          "ORDER BY created_at DESC,id DESC", (owner, bill_id)).fetchall()
    for row in rows:
        result = json.loads(row["result_json"])
        if result.get("reviewed_by_user"):
            return row["id"], result
    raise ValueError("Review and save the bill before comparing it.")


def compare(owner: str, bill_id: str, policy_id: str):
    policy = store.get_document(owner, policy_id)
    if not policy or policy["kind"] != "policy":
        raise LookupError("Policy not found.")
    analysis_id, bill = reviewed_bill(owner, bill_id)
    policy_index = retrieval.load_index(owner, [policy_id])
    queries = [line["description"] + " " + line["category"] for line in bill["items"]]
    from app import semantic
    vectors = semantic.encode(queries, query=True) if queries and policy_index and "semantic" in policy_index[0] else [None] * len(queries)
    items = []
    for index, line in enumerate(bill["items"]):
        evidence = retrieval.rank(policy_index, queries[index], limit=3, semantic_query=vectors[index])
        for source in evidence:
            source["wording"] = next((label for label, words in WORDS.items()
                                      if any(word in source["text"].casefold() for word in words)), "reference only")
        items.append({"index": index, "description": line["description"], "amount": line["amount"],
                      "evidence": evidence, "decision": "requires insurer confirmation"})
    return {"bill_id": bill_id, "policy_id": policy_id, "analysis_id": analysis_id,
            "total": bill["total"], "items": items,
            "estimate": None, "reason": "Eligibility and remaining limits cannot be inferred from matching wording."}


def estimate(owner: str, bill_id: str, policy_id: str, eligible_indices: list[int],
             deductible: Decimal, remaining_limit: Decimal):
    comparison = compare(owner, bill_id, policy_id)
    job = jobs.get_job(owner, policy_id)
    field = (job or {}).get("facts", {}).get("fields", {}).get("copayment")
    if not field or not field.get("verified") or not field.get("page"):
        raise ValueError("Verify a source-linked policy co-payment percentage first.")
    match = re.fullmatch(r"\s*(\d{1,3}(?:\.\d{1,2})?)\s*%\s*", field["value"])
    if not match or Decimal(match.group(1)) > 100:
        raise ValueError("The verified co-payment must be a single percentage.")
    items = comparison["items"]
    if not eligible_indices or len(set(eligible_indices)) != len(eligible_indices) or any(
            i < 0 or i >= len(items) for i in eligible_indices):
        raise ValueError("Select valid, distinct bill lines.")
    money = lambda value: value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    total = sum((Decimal(str(item["amount"])) for item in items), Decimal(0))
    eligible = sum((Decimal(str(items[i]["amount"])) for i in eligible_indices), Decimal(0))
    rate = Decimal(match.group(1)) / 100
    contribution = money(min(max(eligible - deductible, Decimal(0)) * (1 - rate), remaining_limit))
    return {"estimated_insurer_contribution": str(contribution), "estimated_patient_share": str(money(total - contribution)),
            "confirmed_eligible_subtotal": str(money(eligible)), "deductible_assumed": str(deductible),
            "remaining_limit_assumed": str(remaining_limit), "copayment_percent": match.group(1),
            "policy_source": {"page": field["page"], "text": field["source"]},
            "bill_line_indices": eligible_indices, "analysis_id": comparison["analysis_id"],
            "assumption": "Deductible first, then co-payment, then remaining limit. User confirmed applicability; insurer decides."}
