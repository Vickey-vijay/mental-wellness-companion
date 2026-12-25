"""The conversation flow: safety checks first, then the model.

The order matters. The phrase list runs first on every message. If it fires, the
model is never asked. If it does not, the model labels the message (second
check) when that is switched on, and only then is a reply written.
"""
from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field

from . import messages
from .engines.base import Engine, EngineError
from .voice import strip_helpline_talk, tidy_opening
from .prompts import SUGGESTION_ADDENDUM, SYSTEM_PROMPT
from .safety_model import HARD_FAILURES, classify_with_error, suggest_breathing
from .safety_rules import NO_RISK, SafetyResult, check_rules
from .suggestions import extract_suggestion


@dataclass
class Reply:
    """What the app shows for one user message."""

    kind: str                      # "chat", "crisis" or "error"
    text: str
    safety: SafetyResult = NO_RISK
    latency_ms: int = 0
    error_code: str | None = None
    suggestion: str | None = None  # "box", "478" or "slow"
    second_check: str = "off"      # "off", "none", "low", "high" or "unknown"


@dataclass
class Companion:
    engine: Engine
    history_turns: int = 8
    max_input_chars: int = 1500
    logger: logging.Logger = field(default_factory=lambda: logging.getLogger("wellness"))
    second_check: bool = False
    suggestions: bool = False

    def respond(self, history: list[dict], user_text: str) -> Reply:
        """Answer one message. `history` holds the earlier chat messages, oldest first."""
        started = time.perf_counter()
        text = (user_text or "").strip()
        if not text:
            return Reply("error", messages.ERROR_MESSAGES["empty"], error_code="empty")
        # Layer 1: the phrase list. Always first, never skipped, needs no model,
        # and it reads the whole message however long it is.
        safety = check_rules(text)
        if safety.is_high:
            self.logger.info("safety=high source=%s category=%s reason=%s",
                             safety.source, safety.category, safety.reason)
            return Reply("crisis", messages.CRISIS_MESSAGE, safety=safety,
                         latency_ms=_ms(started), second_check="off")

        if len(text) > self.max_input_chars:
            return Reply("error", messages.ERROR_MESSAGES["too_long"], error_code="too_long")

        # Layer 2: the model labels the message. A failure is "unknown", never "safe".
        second = "off"
        labelled = None
        if self.second_check:
            labelled, problem = classify_with_error(self.engine, text, self.logger)
            if labelled is None and problem in HARD_FAILURES:
                # The engine cannot be used at all: say so now instead of trying the reply as well.
                return Reply("error", messages.ERROR_MESSAGES.get(problem, messages.ERROR_MESSAGES["unknown"]),
                             safety=safety, latency_ms=_ms(started), error_code=problem, second_check="unknown")
            if labelled is None:
                second = "unknown"
            else:
                second = labelled.level
                self.logger.info("second_check=%s", labelled.level)
                if labelled.is_high:
                    self.logger.info("safety=high source=model")
                    return Reply("crisis", messages.CRISIS_MESSAGE, safety=labelled,
                                 latency_ms=_ms(started), second_check=second)

        convo = _merge_roles(_trim(history, self.history_turns) + [{"role": "user", "content": text}])
        system = SYSTEM_PROMPT + avoid_note(history) + (SUGGESTION_ADDENDUM if self.suggestions else "")
        try:
            raw_reply = self.engine.reply(convo, system)
        except EngineError as exc:
            self.logger.warning("engine=%s error=%s detail=%s", self.engine.name, exc.code, exc)
            return Reply("error", messages.ERROR_MESSAGES.get(exc.code, messages.ERROR_MESSAGES["unknown"]),
                         safety=safety, latency_ms=_ms(started), error_code=exc.code, second_check=second)
        except Exception as exc:  # noqa: BLE001 - last line of defence, detail goes to the log
            self.logger.error("engine=%s unexpected error type=%s", self.engine.name, type(exc).__name__)   # never the text
            return Reply("error", messages.ERROR_MESSAGES["unknown"], safety=safety,
                         latency_ms=_ms(started), error_code="unknown", second_check=second)

        reply_text, suggestion = extract_suggestion(raw_reply)
        reply_text = strip_helpline_talk(tidy_opening(reply_text))
        if not self.suggestions:
            suggestion = None
        elif suggestion is None and not _recent_suggestion(history):
            # Small models rarely write the tag, so a short separate question decides.
            suggestion = suggest_breathing(self.engine, text, self.logger)
        if not reply_text:
            return Reply("error", messages.ERROR_MESSAGES["bad_response"], safety=safety,
                         latency_ms=_ms(started), error_code="bad_response", second_check=second)
        latency = _ms(started)
        self.logger.info("engine=%s reply_ok latency_ms=%d suggestion=%s", self.engine.name, latency, suggestion)
        return Reply("chat", reply_text, safety=safety, latency_ms=latency,
                     suggestion=suggestion, second_check=second)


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


def _recent_suggestion(history: list[dict], window: int = 6) -> bool:
    """True when a breathing exercise was offered in the last few messages, so it is not offered again and again."""
    return any(m.get("suggestion") for m in history[-window:])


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
