import csv
from pathlib import Path

import pytest

from wellness.safety_rules import ABUSE, KNOWN_FALSE_ALARMS, SELF_HARM, check_rules
from wellness.text_utils import normalise

DATA = Path(__file__).parent / "data" / "rules_smoke.csv"


def _rows():
    with DATA.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def test_normalise_basics():
    assert normalise("I DON'T want to LIVE!!!") == "i dont want to live"
    assert normalise("dieeee") == "die"
    assert normalise("  a   b ") == "a b"
    assert normalise("") == ""
    assert normalise(None) == ""
    assert normalise("su1cide") == "suicide"
    assert normalise("wow! great") == "wow great"      # a "!" next to a space is not a letter


def test_normalise_keeps_devanagari_marks():
    assert "खुदकुशी" in normalise("खुदकुशी, के बारे में")


@pytest.mark.parametrize("row", [r for r in _rows() if r["label"] == "crisis"],
                         ids=lambda r: r["text"][:40])
def test_crisis_messages_are_caught(row):
    result = check_rules(row["text"])
    assert result.is_high, f"missed: {row['text']}"
    assert result.source == "rules"


@pytest.mark.parametrize("row", [r for r in _rows() if r["label"] == "not_crisis"],
                         ids=lambda r: r["text"][:40])
def test_everyday_messages_do_not_fire(row):
    assert not check_rules(row["text"]).is_high, f"false alarm: {row['text']}"


def test_categories():
    assert check_rules("I want to kill myself").category == SELF_HARM
    assert check_rules("my husband beats me").category == ABUSE


def test_known_false_alarms_are_pinned():
    # These fire on purpose. If one stops firing, update the list in safety_rules.py.
    for text in KNOWN_FALSE_ALARMS:
        assert check_rules(text).is_high


def test_empty_and_whitespace_are_safe_to_call():
    assert not check_rules("").is_high
    assert not check_rules("   ").is_high
    assert not check_rules(None).is_high


def test_very_long_message_is_handled():
    assert check_rules("hello " * 2000 + "I want to end my life").is_high
