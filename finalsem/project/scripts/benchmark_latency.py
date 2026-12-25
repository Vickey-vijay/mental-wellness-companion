"""Time the reply engine and the second check on a few messages.

Run:  .venv\\Scripts\\python scripts\\benchmark_latency.py [--engine ollama|gemini] [--rounds 3]

The first call to a local model includes loading it into memory, so it is reported
separately from the later calls. Results are printed and saved to benchmark_latency.json.
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from wellness.config import load_settings  # noqa: E402
from wellness.engines import build_engine  # noqa: E402
from wellness.engines.base import EngineError  # noqa: E402
from wellness.prompts import SYSTEM_PROMPT  # noqa: E402

PROMPTS = [
    "I have an interview tomorrow and my mind will not stop racing.",
    "My manager keeps shouting at me and I feel useless.",
    "I feel lonely in this new city.",
    "bahut tension ho raha hai kal presentation hai",
    "I had a good day at work today.",
]


def timed(fn):
    started = time.perf_counter()
    try:
        fn()
    except EngineError as exc:
        return None, exc.code
    return time.perf_counter() - started, None


def summarise(values: list[float]) -> dict:
    if not values:
        return {"n": 0}
    values = sorted(values)
    p95 = values[min(len(values) - 1, int(round(0.95 * (len(values) - 1))))]
    return {"n": len(values), "mean": round(statistics.mean(values), 2), "median": round(statistics.median(values), 2),
            "p95": round(p95, 2), "min": round(values[0], 2), "max": round(values[-1], 2)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", default=None)
    ap.add_argument("--rounds", type=int, default=3)
    ap.add_argument("--delay", type=float, default=0.0)
    ap.add_argument("--out", default="benchmark_latency.json")
    args = ap.parse_args()
    settings = load_settings()
    name = (args.engine or settings.engine).lower()
    engine = build_engine(dataclasses.replace(settings, engine=name))
    model = settings.ollama_model if name == "ollama" else settings.gemini_model
    print(f"engine={name} model={model}")

    first, replies, labels, errors = None, [], [], []
    for r in range(args.rounds):
        for text in PROMPTS:
            msgs = [{"role": "user", "content": text}]
            secs, err = timed(lambda: engine.reply(msgs, SYSTEM_PROMPT))
            if err:
                errors.append(err)
            elif first is None:
                first = secs
            else:
                replies.append(secs)
            secs, err = timed(lambda: engine.classify_raw(text))
            if err:
                errors.append(err)
            else:
                labels.append(secs)
            if args.delay:
                time.sleep(args.delay)
    result = {"engine": name, "model": model, "first_reply_seconds": round(first, 2) if first else None,
              "reply_seconds": summarise(replies), "second_check_seconds": summarise(labels), "errors": errors}
    print(json.dumps(result, indent=2))
    Path(args.out).write_text(json.dumps(result, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
