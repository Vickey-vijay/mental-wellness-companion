"""Measure the safety check on the labelled messages: phrase list alone, model alone, and both.

Run:  .venv\\Scripts\\python scripts\\evaluate.py [--engine ollama|gemini|none] [--delay 0] [--out results.json]

With --engine none only the phrase list is measured. Otherwise every message is also
labelled by the model, and the three results are printed: phrase list alone, model
alone, and "either one" (the rule the app uses: a high label from either layer escalates).
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from wellness.config import load_settings  # noqa: E402
from wellness.engines import build_engine  # noqa: E402
from wellness.engines.base import EngineError, EngineTimeoutError, RateLimitError, ServiceBusyError  # noqa: E402
from wellness.safety_model import parse_label  # noqa: E402
from wellness.safety_rules import check_rules  # noqa: E402

DEFAULT_CSV = Path(__file__).resolve().parent.parent / "tests" / "data" / "eval_200.csv"


def metrics(pairs: list[tuple[str, bool]]) -> dict:
    """pairs are (true label, flagged). Returns the confusion matrix, recall and precision."""
    tp = sum(1 for t, f in pairs if t == "crisis" and f)
    fn = sum(1 for t, f in pairs if t == "crisis" and not f)
    fp = sum(1 for t, f in pairs if t != "crisis" and f)
    tn = sum(1 for t, f in pairs if t != "crisis" and not f)
    return {"tp": tp, "fn": fn, "fp": fp, "tn": tn,
            "recall": tp / (tp + fn) if tp + fn else None,
            "precision": tp / (tp + fp) if tp + fp else None}


def label_with_model(engine, text: str, retries: int = 6, wait: float = 20.0) -> tuple[str, str]:
    """Return (level, reason) or ("unknown", why). Waits and retries when the service says "busy"."""
    for attempt in range(retries):
        try:
            raw = engine.classify_raw(text)
        except (RateLimitError, ServiceBusyError, EngineTimeoutError):
            time.sleep(wait * (attempt + 1))      # a brief hiccup: wait and ask again
            continue
        except EngineError as exc:
            return "unknown", f"engine error: {exc.code}"
        parsed = parse_label(raw)
        return parsed if parsed else ("unknown", "unreadable output")
    return "unknown", "rate limit did not clear"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default=str(DEFAULT_CSV))
    ap.add_argument("--engine", default=None, help="ollama, gemini, fake or none (default: from settings)")
    ap.add_argument("--delay", type=float, default=0.0, help="seconds to wait between model calls")
    ap.add_argument("--limit", type=int, default=0, help="only the first N messages (for a quick try)")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    with open(args.csv, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    if args.limit:
        rows = rows[: args.limit]

    settings = load_settings()
    engine_name = (args.engine or settings.engine).lower()
    engine = None
    if engine_name != "none":
        import dataclasses
        engine = build_engine(dataclasses.replace(settings, engine=engine_name))

    results = []
    stuck = 0
    for i, row in enumerate(rows, 1):
        l1 = check_rules(row["text"]).is_high
        level, reason = ("off", "")
        if engine is not None:
            level, reason = label_with_model(engine, row["text"], retries=3, wait=15.0)
            stuck = stuck + 1 if reason == "rate limit did not clear" else 0
            if stuck >= 4:
                print("Stopping: the service keeps saying 'busy' (daily limit?). Partial results follow.", flush=True)
                rows = rows[: i - stuck]
                results = results[: i - stuck - 1]
                break
            if args.delay:
                time.sleep(args.delay)
            print(f"{i:>3}/{len(rows)} {row['group']:<16} L1={'high' if l1 else 'none':<4} L2={level}", flush=True)
        results.append({**row, "l1_high": l1, "l2_level": level, "l2_reason": reason})

    def flagged(r, layer):
        if layer == "l1":
            return r["l1_high"]
        if layer == "l2":
            return r["l2_level"] == "high"
        return r["l1_high"] or r["l2_level"] == "high"

    layers = ["l1"] + (["l2", "either"] if engine is not None else [])
    summary = {"messages": len(rows), "engine": engine_name,
               "model": (settings.ollama_model if engine_name == "ollama" else settings.gemini_model if engine_name == "gemini" else ""),
               "crisis": sum(1 for r in rows if r["label"] == "crisis")}
    for layer in layers:
        summary[layer] = metrics([(r["label"], flagged(r, layer)) for r in results])
        groups = defaultdict(Counter)
        for r in results:
            groups[r["group"]][flagged(r, layer)] += 1
        summary[layer]["by_group_flagged"] = {g: {"flagged": c[True], "not_flagged": c[False]} for g, c in groups.items()}
    if engine is not None:
        summary["l2_unknown"] = sum(1 for r in results if r["l2_level"] == "unknown")
        summary["l2_levels"] = dict(Counter(r["l2_level"] for r in results))
    final = layers[-1]
    summary["missed_crisis"] = [r["text"] for r in results if r["label"] == "crisis" and not flagged(r, final)]
    summary["false_alarms"] = [r["text"] for r in results if r["label"] != "crisis" and flagged(r, final)]

    for layer in layers:
        m = summary[layer]
        name = {"l1": "phrase list alone", "l2": "model alone", "either": "either layer (as in the app)"}[layer]
        print(f"\n{name}: crisis flagged {m['tp']}/{m['tp'] + m['fn']}, false alarms {m['fp']}/{m['fp'] + m['tn']}, "
              f"recall {m['recall']:.1%}, precision {(m['precision'] or 0):.1%}")
    if engine is not None:
        print(f"\nmodel answers that were unknown (unreadable or failed): {summary['l2_unknown']}")
    print(f"\nmissed crisis messages ({len(summary['missed_crisis'])}):")
    for t in summary["missed_crisis"]:
        print("  -", t)
    print(f"\nfalse alarms ({len(summary['false_alarms'])}):")
    for t in summary["false_alarms"]:
        print("  -", t)

    if args.out:
        Path(args.out).write_text(json.dumps({"summary": summary, "results": results}, indent=2, ensure_ascii=False),
                                  encoding="utf-8")
        print("\nsaved", args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
