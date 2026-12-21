"""Compare a baseline category rule with the current parser on synthetic cases."""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.rules import category_for

DATA = Path(__file__).with_name("synthetic_cases.csv")


def main() -> None:
    with DATA.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) < 50:
        raise SystemExit(f"Expected at least 50 synthetic cases, found {len(rows)}")
    baseline_correct = sum("Other" == row["expected_category"] for row in rows)
    current_correct = sum(category_for(row["description"]) == row["expected_category"] for row in rows)
    n = len(rows)
    print("DATASET: synthetic, generated examples; not real bills")
    print(f"Baseline v1 (all Other): {baseline_correct}/{n} = {baseline_correct/n:.1%}")
    print(f"Rules v2: {current_correct}/{n} = {current_correct/n:.1%}")
    print("Metric: category exact match; scope is only this synthetic category fixture.")


if __name__ == "__main__":
    main()
