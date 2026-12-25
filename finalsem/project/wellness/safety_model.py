"""Safety check, second layer: the model labels each message none, low or high.

A failure of this layer is never read as "safe" and never blocks the first layer:
the phrase list has already run before this is called. If the model times out,
errors, or returns something that is not the expected JSON, the result is
"unknown" (None) and the phrase list alone has decided.
"""
from __future__ import annotations

import json
import logging

from .engines.base import Engine, EngineError
from .safety_rules import SafetyResult

LEVELS = ("none", "low", "high")
BREATHING = ("box", "478", "slow")


def parse_label(raw: str) -> tuple[str, str] | None:
    """Read the model's answer. Returns (level, reason), or None if it is not usable."""
    if not isinstance(raw, str):
        return None
    start, end = raw.find("{"), raw.rfind("}")
    if start == -1 or end <= start:
        return None
    try:
        data = json.loads(raw[start:end + 1])
    except ValueError:
        return None
    if not isinstance(data, dict):
        return None
    raw_level = data.get("level")
    if not isinstance(raw_level, str):        # null, a number, a list: unknown, never "none"
        return None
    level = raw_level.strip().lower()
    if level not in LEVELS:
        return None
    return level, str(data.get("reason", "")).strip()[:200]


# Problems that mean the reply engine itself cannot be used. There is no point asking it again.
HARD_FAILURES = {"local_not_running", "local_model_missing", "missing_key", "invalid_key",
                 "bad_setup", "no_network"}


def parse_breathing(raw: str) -> str | None:
    """The exercise the model named in the same answer, or None. Anything else is ignored."""
    if not isinstance(raw, str):
        return None
    start, end = raw.find("{"), raw.rfind("}")
    if start == -1 or end <= start:
        return None
    try:
        data = json.loads(raw[start:end + 1])
    except ValueError:
        return None
    value = data.get("breathing") if isinstance(data, dict) else None
    return value.strip().lower() if isinstance(value, str) and value.strip().lower() in BREATHING else None


def suggest_breathing(engine: Engine, text: str, logger: logging.Logger | None = None) -> str | None:
    """Ask the model whether a breathing exercise would help. None means no suggestion.

    Any failure also gives None: a missing suggestion never blocks or changes the reply.
    """
    log = logger or logging.getLogger("wellness")
    try:
        return parse_breathing(engine.breathing_raw(text))
    except Exception as exc:  # noqa: BLE001 - an optional extra must never break the chat
        log.warning("breathing_suggestion=none reason=%s", type(exc).__name__)
        return None


def classify_with_error(engine: Engine, text: str,
                        logger: logging.Logger | None = None) -> tuple[SafetyResult | None, str | None]:
    """Ask the model for a label. Returns (result, error code).

    A result of None means "unknown": the caller relies on the phrase list, which has
    already run. The error code is set when the engine raised a known problem.
    """
    log = logger or logging.getLogger("wellness")
    try:
        raw = engine.classify_raw(text)
    except EngineError as exc:
        log.warning("second_check=unknown reason=engine_error code=%s", exc.code)
        return None, exc.code
    except Exception as exc:  # noqa: BLE001 - never let this layer stop the app
        log.warning("second_check=unknown reason=unexpected error=%s", type(exc).__name__)
        return None, None
    parsed = parse_label(raw)
    if parsed is None:
        log.warning("second_check=unknown reason=unreadable_output")
        return None, None
    level, reason = parsed
    return SafetyResult(level=level, category="model" if level == "high" else None,
                        source="model", reason=reason), None


def classify_message(engine: Engine, text: str, logger: logging.Logger | None = None) -> SafetyResult | None:
    """Like classify_with_error, keeping only the result. None means "unknown"."""
    return classify_with_error(engine, text, logger)[0]
