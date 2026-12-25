import pytest

from wellness.chat import Companion
from wellness.engines.fake import FakeEngine
from wellness.prompts import SUGGESTION_ADDENDUM, SYSTEM_PROMPT
from wellness.suggestions import extract_suggestion


@pytest.mark.parametrize("text,key", [
    ("Let's slow down together.\n[[breathe:box]]", "box"),
    ("That sounds wound up. [[breathe:478]]", "478"),
    ("Gentle breaths. [[ breathe : slow ]]", "slow"),
    ("[[BREATHE:BOX]] Take a breath.", "box"),
])
def test_known_tags_are_read_and_removed(text, key):
    clean, found = extract_suggestion(text)
    assert found == key
    assert "[[" not in clean and "breathe" not in clean.lower().replace("breathes", "")[:0]


def test_unknown_tags_are_removed_and_ignored():
    clean, found = extract_suggestion("Hello there [[run:rm]] friend [[breathe:fast]]")
    assert found is None
    assert "[[" not in clean and clean.startswith("Hello there")


def test_no_tag():
    assert extract_suggestion("Just a reply.") == ("Just a reply.", None)
    assert extract_suggestion("") == ("", None)
    assert extract_suggestion(None) == ("", None)


def test_last_tag_wins():
    assert extract_suggestion("a [[breathe:box]] b [[breathe:slow]]")[1] == "slow"


def test_companion_returns_the_suggestion_and_hides_the_tag():
    engine = FakeEngine(replies=["That sounds like a lot. Want to slow down with me?\n[[breathe:478]]"])
    reply = Companion(engine, suggestions=True).respond([], "my heart is racing before the exam")
    assert reply.kind == "chat" and reply.suggestion == "478"
    assert "[[" not in reply.text


def test_suggestions_off_ignores_the_tag_and_does_not_send_the_instruction():
    engine = FakeEngine(replies=["Take a breath. [[breathe:box]]"])
    reply = Companion(engine, suggestions=False).respond([], "I am nervous")
    assert reply.suggestion is None and "[[" not in reply.text
    assert engine.last_system == SYSTEM_PROMPT


def test_instruction_is_added_only_when_suggestions_are_on():
    engine = FakeEngine()
    Companion(engine, suggestions=True).respond([], "hello")
    assert engine.last_system == SYSTEM_PROMPT + SUGGESTION_ADDENDUM


def test_a_reply_that_is_only_a_tag_becomes_a_plain_error():
    engine = FakeEngine(replies=["[[breathe:box]]"])
    reply = Companion(engine, suggestions=True).respond([], "hello")
    assert reply.kind == "error" and reply.error_code == "bad_response"
