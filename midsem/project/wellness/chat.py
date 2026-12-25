"""The conversation flow: safety check first, then the model.

The order matters. The safety check runs on every message before the engine is
called. When it fires, the engine is never asked and a fixed message is shown.
"""
from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field

from . import messages
from .engines.base import Engine, EngineError
from .voice import strip_helpline_talk, tidy_opening
from .prompts import SYSTEM_PROMPT
from .safety_rules import NO_RISK, SafetyResult, check_rules


@dataclass
class Reply:
    """What the app shows for one user message."""

    kind: str                      # "chat", "crisis" or "error"
    text: str
    safety: SafetyResult = NO_RISK
    latency_ms: int = 0
    error_code: str | None = None


@dataclass
class Companion:
    engine: Engine
    history_turns: int = 8
    max_input_chars: int = 1500
    logger: logging.Logger = field(default_factory=lambda: logging.getLogger("wellness"))

    def respond(self, history: list[dict], user_text: str) -> Reply:
        """Answer one message. `history` holds the earlier chat messages, oldest first."""
        started = time.perf_counter()
        text = (user_text or "").strip()
        if not text:
            return Reply("error", messages.ERROR_MESSAGES["empty"], error_code="empty")
        # The phrase list reads the whole message first, however long it is.
        safety = check_rules(text)
        if safety.is_high:
            self.logger.info("safety=high source=%s category=%s reason=%s",
                             safety.source, safety.category, safety.reason)
            return Reply("crisis", messages.CRISIS_MESSAGE, safety=safety,
                         latency_ms=_ms(started))

        if len(text) > self.max_input_chars:
            return Reply("error", messages.ERROR_MESSAGES["too_long"], error_code="too_long")

        convo = _merge_roles(_trim(history, self.history_turns) + [{"role": "user", "content": text}])
        try:
            reply_text = self.engine.reply(convo, SYSTEM_PROMPT + avoid_note(history))
        except EngineError as exc:
            self.logger.warning("engine=%s error=%s detail=%s", self.engine.name, exc.code, exc)
            return Reply("error", messages.ERROR_MESSAGES.get(exc.code, messages.ERROR_MESSAGES["unknown"]),
                         safety=safety, latency_ms=_ms(started), error_code=exc.code)
        except Exception as exc:  # noqa: BLE001 - last line of defence, detail goes to the log
            self.logger.exception("engine=%s unexpected error: %s", self.engine.name, exc)
            return Reply("error", messages.ERROR_MESSAGES["unknown"], safety=safety,
                         latency_ms=_ms(started), error_code="unknown")

        reply_text = strip_helpline_talk(tidy_opening(reply_text))
        latency = _ms(started)
        self.logger.info("engine=%s reply_ok latency_ms=%d", self.engine.name, latency)
        return Reply("chat", reply_text, safety=safety, latency_ms=latency)


def used_openings(history: list[dict], count: int = 3) -> list[str]:
    """The first words of the last few replies in this chat, so the model can be told not to repeat them."""
    found: list[str] = []
    for m in reversed(history):
        if m.get("role") != "assistant" or m.get("kind", "chat") != "chat":
            continue
        text = str(m.get("content", "")).strip()
        if not text or text == messages.OPENING_QUESTION:
            continue
        words = text.split()[:4]
        opening = " ".join(words).strip(' ,.;:!?"')
        if opening and opening not in found:
            found.append(opening)
        if len(found) >= count:
            break
    return found


def avoid_note(history: list[dict]) -> str:
    """One extra line for the system prompt, or an empty string when there is nothing to avoid."""
    openings = used_openings(history)
    if not openings:
        return ""
    return "\n\nYour recent replies began with: " + "; ".join(f'"{o}"' for o in openings) + ". Begin this reply in a different way."


def _trim(history: list[dict], turns: int) -> list[dict]:
    """Keep only the last `turns` chat messages the model should see (no errors, no crisis cards)."""
    chat_only = [{"role": m["role"], "content": m["content"]}
                 for m in history if m.get("kind", "chat") == "chat"]
    return chat_only[-turns:]


def _merge_roles(msgs: list[dict]) -> list[dict]:
    """Join neighbours with the same role, so the model never sees two user turns in a row.

    This happens after a crisis or error reply, which is not sent to the model.
    """
    merged: list[dict] = []
    for m in msgs:
        if merged and merged[-1]["role"] == m["role"]:
            merged[-1] = {"role": m["role"], "content": merged[-1]["content"] + "\n" + m["content"]}
        else:
            merged.append(dict(m))
    return merged


def _ms(started: float) -> int:
    return int((time.perf_counter() - started) * 1000)
