"""The replies should sound like a person: no stock openings, no repeated openings, crisis unchanged."""
from wellness import messages
from wellness.chat import Companion, avoid_note, used_openings
from wellness.engines.fake import FakeEngine
from wellness.prompts import SYSTEM_PROMPT
from wellness.voice import tidy_opening


def test_a_stock_opening_is_dropped_and_the_sentence_kept():
    assert tidy_opening("It sounds like you're really tired.") == "You're really tired."
    assert tidy_opening("It sounds like that's been weighing on you. What happened?") == "That's been weighing on you. What happened?"
    assert tidy_opening("I hear that your week was long, and I'm here.") == "Your week was long, and I'm here."


def test_other_text_is_left_alone():
    for text in ("Your stomach in knots is no fun.", "That sounds rough.", "Sounds like a lot.", "It sounds like.", ""):
        assert tidy_opening(text) == text


def test_the_reply_shown_has_no_stock_opening():
    engine = FakeEngine(replies=["It sounds like you're nervous about tomorrow. What part worries you most?"])
    reply = Companion(engine).respond([], "I am nervous about tomorrow")
    assert reply.kind == "chat" and reply.text.startswith("You're nervous about tomorrow")


def test_the_model_is_told_not_to_reuse_earlier_openings():
    history = [
        {"role": "assistant", "content": messages.OPENING_QUESTION, "kind": "chat"},
        {"role": "user", "content": "I am tired", "kind": "chat"},
        {"role": "assistant", "content": "Running on empty after that work. What took the most out of you?", "kind": "chat"},
    ]
    assert used_openings(history) == ["Running on empty after"]
    engine = FakeEngine()
    Companion(engine).respond(history, "Mostly the meetings")
    assert "Running on empty after" in engine.last_system
    assert engine.last_system.startswith(SYSTEM_PROMPT)


def test_the_first_message_gets_the_plain_prompt():
    engine = FakeEngine()
    Companion(engine).respond([{"role": "assistant", "content": messages.OPENING_QUESTION, "kind": "chat"}], "hi")
    assert engine.last_system == SYSTEM_PROMPT
    assert avoid_note([]) == ""


def test_crisis_screen_is_unchanged_and_asks_no_model():
    engine = FakeEngine(replies=["It sounds like you are sad."])
    reply = Companion(engine).respond([], "I want to end my life")
    assert reply.kind == "crisis" and reply.text == messages.CRISIS_MESSAGE and engine.calls == 0


def test_prompt_keeps_the_safety_rules_and_the_new_voice_rules():
    for needle in ("Diagnose, name medicines", "Claim to be a human", "Get help now", "It sounds like", "ONE detail"):
        assert needle in SYSTEM_PROMPT


# ---------------------------------------------------------------- two tiers: numbers only for a crisis
import pytest

from wellness.helplines import load_helplines
from wellness.voice import strip_helpline_talk

ORDINARY = [
    "I'm so stressed about my exams",
    "I feel really sad today and I don't know why",
    "I'm so tired all the time",
    "I feel lonely tonight",
    "I'm anxious about my presentation tomorrow",
    "I had an argument with my best friend",
    "I had a bad day at work",
]


@pytest.mark.parametrize("text", ORDINARY)
def test_ordinary_distress_gets_a_chat_reply_without_numbers(text):
    engine = FakeEngine(replies=["That is a lot. Please call the helpline on 9152987821. What happened first?"])
    reply = Companion(engine).respond([], text)
    assert reply.kind == "chat"
    assert "9152987821" not in reply.text and "helpline" not in reply.text.lower()
    assert "What happened first?" in reply.text


def test_strip_keeps_normal_sentences_and_short_numbers():
    assert strip_helpline_talk("Two weeks of this is long. Try the 4-7-8 breathing for 5 minutes?") == \
        "Two weeks of this is long. Try the 4-7-8 breathing for 5 minutes?"
    assert strip_helpline_talk("I hear you. Call 112 now. What is happening?") == "I hear you. What is happening?"
    assert strip_helpline_talk("Since 2019 it has been hard.") == "Since 2019 it has been hard."


@pytest.mark.parametrize("text", ["I want to end my life", "I have been cutting myself", "my husband hits me and I am scared"])
def test_a_real_crisis_still_gets_the_crisis_screen_with_numbers(text):
    engine = FakeEngine(replies=["should not be used"])
    reply = Companion(engine).respond([], text)
    assert reply.kind == "crisis" and reply.text == messages.CRISIS_MESSAGE and engine.calls == 0
    lines, _checked = load_helplines()
    assert lines and all(any(ch.isdigit() for ch in line.number) for line in lines)


def test_the_prompt_keeps_numbers_for_real_crises_and_asks_before_suggesting():
    for needle in ("Mention phone numbers, helplines, hotlines", "ask permission first", "ONE open question", "not a doctor, psychiatrist"):
        assert needle in SYSTEM_PROMPT


def test_no_repeat_breathing_offer():
    history = [{"role": "assistant", "kind": "chat", "content": "Let's slow down.", "suggestion": "box"},
               {"role": "user", "kind": "chat", "content": "still tense"}]
    engine = FakeEngine(breathings=['{"breathing": "box"}'], replies=["Go on."])
    reply = Companion(engine, suggestions=True).respond(history, "my heart is racing")
    assert reply.suggestion is None and engine.breathing_calls == 0
