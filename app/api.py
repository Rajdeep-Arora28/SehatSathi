from decimal import Decimal, InvalidOperation
import re

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="SehatSathi API", version="0.1.0")


class BillLine(BaseModel):
    description: str
    amount: Decimal
    category: str
    review_required: bool = False


class BillReview(BaseModel):
    source_label: str
    items: list[BillLine]
    total: Decimal
    possible_duplicates: list[str] = Field(default_factory=list)
    disclaimer: str = "Check every item against the original bill. This is not a finding of billing error."


class BillTextRequest(BaseModel):
    text: str = Field(min_length=1, max_length=20000)


def parse_bill_text(text: str) -> BillReview:
    """Parse simple `description | amount` rows from user supplied text.

    This first slice is deterministic and does not perform OCR or make an AI claim.
    """
    items: list[BillLine] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or "|" not in line:
            continue
        description, raw_amount = (part.strip() for part in line.rsplit("|", 1))
        raw_amount = raw_amount.replace(",", "").replace("₹", "").strip()
        try:
            amount = Decimal(raw_amount)
        except InvalidOperation:
            continue
        if not description or amount < 0:
            continue
        lower = description.lower()
        category = "Room" if any(w in lower for w in ("room", "bed")) else (
            "Medicine" if any(w in lower for w in ("medicine", "drug", "tablet")) else (
                "Procedure" if any(w in lower for w in ("test", "scan", "procedure")) else "Other"
            )
        )
        items.append(BillLine(description=description, amount=amount, category=category))

    if not items:
        raise HTTPException(status_code=422, detail="No readable `description | amount` rows found.")

    seen: set[tuple[str, Decimal]] = set()
    duplicates: list[str] = []
    for item in items:
        key = (re.sub(r"\s+", " ", item.description.lower()), item.amount)
        if key in seen:
            item.review_required = True
            duplicates.append(item.description)
        seen.add(key)

    return BillReview(
        source_label="Pasted text (not OCR)",
        items=items,
        total=sum((item.amount for item in items), Decimal("0.00")),
        possible_duplicates=duplicates,
    )


@app.get("/health")
def health() -> dict[str, str]:
    """Return a basic liveness response."""
    return {"status": "ok", "service": "sehatsaathi-api"}


@app.post("/api/bills/parse-text", response_model=BillReview)
def parse_text_bill(request: BillTextRequest) -> BillReview:
    return parse_bill_text(request.text)
