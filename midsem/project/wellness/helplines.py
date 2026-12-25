"""Helpline numbers, kept in one file so they can change without touching code."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

DEFAULT_PATH = Path(__file__).with_name("helplines.json")


@dataclass(frozen=True)
class Helpline:
    name: str
    operator: str
    number: str
    alt_number: str
    tel: str
    hours: str
    note: str


def load_helplines(path: Path = DEFAULT_PATH) -> tuple[list[Helpline], str]:
    """Return the helplines and the date they were last checked."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    services = [Helpline(**item) for item in data["services"]]
    if not services:
        raise ValueError("The helpline file has no services in it.")
    return services, data.get("last_checked", "")
