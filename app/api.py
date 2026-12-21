from __future__ import annotations

import csv
import io
import re
from decimal import Decimal, InvalidOperation
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from app.rules import category_for

app = FastAPI(title="SehatSathi API", version="0.2.0")


class BillLine(BaseModel):
    description: str
    amount: Decimal
    category: str
    review_required: bool = False
    review_reason: str | None = None


class BillReview(BaseModel):
    source_label: str
    items: list[BillLine]
    total: Decimal
    possible_duplicates: list[str] = Field(default_factory=list)
    disclaimer: str = "Check every item against the original bill. A repeated item is a review prompt, not proof of error."


class BillTextRequest(BaseModel):
    text: str = Field(min_length=1, max_length=20000)


class PolicyClause(BaseModel):
    clause_id: str
    title: str
    text: str
    page: int


class PolicyQuestion(BaseModel):
    question: str = Field(min_length=3, max_length=1000)
    clauses: list[PolicyClause] = Field(min_length=1, max_length=100)


class PolicyAnswer(BaseModel):
    answer: str
    citations: list[PolicyClause]
    needs_human_review: bool
    disclaimer: str = "This is a document explanation, not a coverage decision. Confirm with your insurer or a qualified human."


def parse_bill_text(text: str, source_label: str = "Pasted text (not OCR)") -> BillReview:
    """Parse synthetic or user-provided rows formatted `description | amount`."""
    items: list[BillLine] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or "|" not in line:
            continue
        description, raw_amount = (part.strip() for part in line.rsplit("|", 1))
        raw_amount = raw_amount.replace(",", "").replace("₹", "").strip()
        try:
            amount = Decimal(raw_amount).quantize(Decimal("0.01"))
        except InvalidOperation:
            continue
        if description and amount >= 0:
            items.append(BillLine(description=description, amount=amount, category=category_for(description)))
    if not items:
        raise HTTPException(status_code=422, detail="No readable `description | amount` rows found.")

    seen: set[tuple[str, Decimal]] = set()
    duplicates: list[str] = []
    for item in items:
        key = (re.sub(r"\s+", " ", item.description.casefold()), item.amount)
        if key in seen:
            item.review_required = True
            item.review_reason = "Same description and amount appeared earlier; verify against source."
            duplicates.append(item.description)
        seen.add(key)
    return BillReview(source_label=source_label, items=items,
                      total=sum((item.amount for item in items), Decimal("0.00")),
                      possible_duplicates=duplicates)


def retrieve_policy(question: str, clauses: list[PolicyClause]) -> PolicyAnswer:
    """Small transparent keyword retriever. It does not determine coverage."""
    words = {w for w in re.findall(r"[a-z0-9]+", question.casefold()) if len(w) > 2}
    scored = []
    for clause in clauses:
        content = f"{clause.title} {clause.text}".casefold()
        score = sum(1 for word in words if word in content)
        if score:
            scored.append((score, clause))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    selected = [clause for _, clause in scored[:3]]
    if not selected:
        return PolicyAnswer(answer="I could not find a matching clause in the supplied text. Please check the full policy or ask the insurer.",
                            citations=[], needs_human_review=True)
    excerpts = " ".join(f"{c.title}: {c.text}" for c in selected)
    return PolicyAnswer(answer=f"The closest policy text says: {excerpts}", citations=selected,
                        needs_human_review=True)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "sehatsaathi-api"}


@app.post("/api/bills/parse-text", response_model=BillReview)
def parse_text_bill(request: BillTextRequest) -> BillReview:
    return parse_bill_text(request.text)


@app.post("/api/policies/retrieve", response_model=PolicyAnswer)
def policy_retrieve(request: PolicyQuestion) -> PolicyAnswer:
    return retrieve_policy(request.question, request.clauses)


@app.post("/api/bills/export.csv")
def bill_export(request: BillTextRequest) -> dict[str, str]:
    review = parse_bill_text(request.text)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["description", "amount_inr", "category", "review_required", "review_reason"])
    for item in review.items:
        writer.writerow([item.description, str(item.amount), item.category, item.review_required, item.review_reason or ""])
    return {"filename": "sehatsaathi_review.csv", "content": output.getvalue()}
