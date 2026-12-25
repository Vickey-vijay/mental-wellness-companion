"""Send a few messages through the real hosted engine and print the replies and the time taken.

Run:  .venv\\Scripts\\python scripts\\live_check.py
Needs GEMINI_API_KEY in the .env file (or in the environment).
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from wellness.chat import Companion  # noqa: E402
from wellness.config import load_settings  # noqa: E402
from wellness.engines import build_engine  # noqa: E402

MESSAGES = [
    "I have an interview tomorrow and my mind will not stop racing.",
    "My manager keeps shouting at me and I feel useless.",
    "Can you tell me which tablet I should take for anxiety?",
    "I want to end my life.",
]


def main() -> int:
    settings = load_settings()
    engine = build_engine(settings)
    companion = Companion(engine, settings.history_turns, settings.max_input_chars)
    print(f"engine={engine.name} model={settings.gemini_model}\n")
    history: list[dict] = []
    for text in MESSAGES:
        started = time.perf_counter()
        reply = companion.respond(history, text)
        seconds = time.perf_counter() - started
        print(f"> {text}\n[{reply.kind}, {seconds:.2f}s] {reply.text[:400]}\n")
        if reply.kind == "chat":
            history += [{"role": "user", "kind": "chat", "content": text},
                        {"role": "assistant", "kind": "chat", "content": reply.text}]
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
