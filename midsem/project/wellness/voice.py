"""Keeps the replies sounding like a person, not a template.

Small models often start every reply with the same stock phrase even when told not to. This removes
that stock opening and keeps the rest of the sentence. It never adds words and never touches the
crisis screen, which is fixed text.
"""
from __future__ import annotations

import re

_STOCK_OPENING = re.compile(
    r"^\s*(?:it sounds like|it sounds as if|it seems like|it seems that|it looks like|"
    r"i hear that|i can hear that|i can tell that|it makes sense that|i understand that)\s+",
    re.IGNORECASE,
)
_MIN_WORDS_LEFT = 3


def tidy_opening(text: str) -> str:
    """Drop a stock opening such as "It sounds like", so "It sounds like you're tired." becomes "You're tired."."""
    match = _STOCK_OPENING.match(text)
    if not match:
        return text
    rest = text[match.end():]
    if len(rest.split()) < _MIN_WORDS_LEFT:
        return text
    rest = rest.lstrip()
    if rest[:1].islower():
        rest = rest[0].upper() + rest[1:]
    return rest


_NUMBERS = re.compile(r"(?<![\w.])(?!(?:19|20)\d\d\b)\d{3,}(?![\w.])|helpline|hotline|crisis line|emergency number", re.IGNORECASE)
_SENTENCES = re.compile(r"(?<=[.!?])\s+")


def strip_helpline_talk(text: str) -> str:
    """Remove any sentence that gives phone numbers or helplines. Numbers belong only on the crisis screen.

    This is applied to ordinary replies only. A real crisis never reaches the model: the app shows its own
    fixed crisis screen with the helpline cards.
    """
    parts = _SENTENCES.split(text.strip())
    kept = [p for p in parts if not _NUMBERS.search(p)]
    return " ".join(kept).strip()
