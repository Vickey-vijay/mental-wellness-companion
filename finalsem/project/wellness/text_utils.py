"""Small text helpers shared by the safety check."""
from __future__ import annotations

import re
import unicodedata

_LOOKALIKE_MAP = {"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "@": "a", "$": "s", "!": "i"}
_LOOKALIKE = re.compile(r"(?<=[a-z])[01345@$!](?=[a-z])")
_REPEATS = re.compile(r"(.)\1{2,}")
_SPACES = re.compile(r"\s+")


def normalise(text: str) -> str:
    """Make a message easy to match.

    Lower-case it, drop apostrophes (so "don't" and "dont" look the same), turn
    every other mark that is not a letter, a combining mark or a digit into a
    space, and shrink a letter repeated three or more times to one ("dieee" ->
    "die"). Devanagari letters and vowel signs are kept as they are.
    """
    text = unicodedata.normalize("NFKC", text or "").casefold()
    text = text.replace("'", "").replace("’", "").replace("`", "")
    # Letters written as look-alike symbols inside a word: "su1cide", "d1e", "k!ll".
    text = _LOOKALIKE.sub(lambda m: _LOOKALIKE_MAP[m.group(0)], text)
    kept = []
    for ch in text:
        if unicodedata.category(ch)[0] in ("L", "M", "N"):
            kept.append(ch)
        else:
            kept.append(" ")
    text = _REPEATS.sub(r"\1", "".join(kept))
    return _SPACES.sub(" ", text).strip()
