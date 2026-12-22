"""Narrow bill text parsing check on generated fixtures; not OCR quality."""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.api import parse_bill_text

DATA = Path(__file__).with_name("synthetic_bill_cases.csv")


def main() -> None:
    with DATA.open(encoding="utf-8-sig", newline="") as stream:
        cases = list(csv.DictReader(stream))
    passed = 0
    for case in cases:
        result = parse_bill_text(case["source_text"])
        ok = len(result.items) == int(case["expected_items"]) and str(result.total) == f"{Decimal(case['expected_total']):.2f}"
        passed += int(ok)
    print(f"DATASET: {len(cases)} generated synthetic one-line bills; no scans/OCR")
    print(f"Item count and amount parse exact match: {passed}/{len(cases)} = {passed/len(cases):.1%}")


if __name__ == "__main__":
    from decimal import Decimal
    main()
