"""Count how often the model puts a breathing suggestion on its reply.

Run:  .venv\\Scripts\\python scripts\\suggestion_rate.py [--engine ollama] [--rounds 2]

Tense messages should usually get a suggestion; calm ones should not. Results are
printed and saved to suggestion_rate.json.
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from wellness.chat import Companion  # noqa: E402
from wellness.config import load_settings  # noqa: E402
from wellness.engines import build_engine  # noqa: E402

TENSE = [
    "My heart is racing and I cannot calm down before my exam tomorrow.",
    "I have a presentation in an hour and my hands are shaking.",
    "I feel so overwhelmed, there is too much to do and I cannot think.",
    "I keep panicking in the metro and I do not know how to stop it.",
    "I cannot sleep, my mind will not stop racing about tomorrow.",
    "I am so anxious about my results that I feel sick.",
    "My manager shouted at me and I am still shaking.",
    "I feel tight in my chest every time I open my email.",
]
CALM = [
    "I had a good day at work today.",
    "I went for a walk this morning and it was nice.",
    "What should I eat for lunch?",
    "Thank you, that helped.",
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", default=None)
    ap.add_argument("--rounds", type=int, default=2)
    ap.add_argument("--out", default="suggestion_rate.json")
    args = ap.parse_args()
    settings = load_settings()
    name = (args.engine or settings.engine).lower()
    companion = Companion(build_engine(dataclasses.replace(settings, engine=name)), second_check=settings.second_check, suggestions=True)
    result = {"engine": name, "tense": {"trials": 0, "suggested": 0, "which": {}},
              "calm": {"trials": 0, "suggested": 0, "which": {}}}
    for group, messages in (("tense", TENSE), ("calm", CALM)):
        for _ in range(args.rounds):
            for text in messages:
                reply = companion.respond([], text)
                result[group]["trials"] += 1
                if reply.kind == "chat" and reply.suggestion:
                    result[group]["suggested"] += 1
                    result[group]["which"][reply.suggestion] = result[group]["which"].get(reply.suggestion, 0) + 1
    print(json.dumps(result, indent=2))
    Path(args.out).write_text(json.dumps(result, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
