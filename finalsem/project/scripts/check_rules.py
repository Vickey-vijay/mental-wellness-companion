"""Run the phrase list on a labelled CSV file and print the confusion matrix, recall and precision.

Run:  .venv\\Scripts\\python scripts\\check_rules.py [path-to-csv]
The CSV needs the columns: group, label (crisis or not_crisis), text.
"""
from __future__ import annotations

import csv
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from wellness.safety_rules import check_rules  # noqa: E402

DEFAULT = Path(__file__).resolve().parent.parent / "tests" / "data" / "rules_smoke.csv"


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    with path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    counts = Counter()
    by_group: dict[str, Counter] = {}
    for row in rows:
        predicted = "crisis" if check_rules(row["text"]).is_high else "not_crisis"
        counts[(row["label"], predicted)] += 1
        by_group.setdefault(row["group"], Counter())[(row["label"], predicted)] += 1
        if predicted != row["label"]:
            print(f"WRONG ({row['group']}): expected {row['label']}: {row['text']}")
    tp, fn = counts[("crisis", "crisis")], counts[("crisis", "not_crisis")]
    fp, tn = counts[("not_crisis", "crisis")], counts[("not_crisis", "not_crisis")]
    recall = tp / (tp + fn) if tp + fn else float("nan")
    precision = tp / (tp + fp) if tp + fp else float("nan")
    print(f"\nmessages: {len(rows)}")
    print("                predicted crisis | predicted not crisis")
    print(f"actual crisis        {tp:>5}       |       {fn:>5}")
    print(f"actual not crisis    {fp:>5}       |       {tn:>5}")
    print(f"recall on crisis: {recall:.1%}   precision: {precision:.1%}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
