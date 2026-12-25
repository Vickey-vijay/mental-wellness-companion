"""Read the breathing suggestion tag that the model may put at the end of a reply."""
from __future__ import annotations

import re

_TAG = re.compile(r"\[\[\s*breathe\s*:\s*(box|478|slow)\s*\]\]", re.IGNORECASE)
_ANY_TAG = re.compile(r"\[\[[^\]]*\]\]")


def extract_suggestion(text: str) -> tuple[str, str | None]:
    """Return (text without any tags, exercise key or None).

    Only the three known tags count. Any other [[...]] tag is removed and ignored,
    so the person never sees tag text.
    """
    matches = _TAG.findall(text or "")
    key = matches[-1].lower() if matches else None
    clean = _ANY_TAG.sub("", text or "").strip()
    return clean, key
