import pytest

from wellness import messages
from wellness.chat import Companion
from wellness.engines.base import EngineTimeoutError, NoNetworkError
from wellness.engines.fake import FakeEngine
from wellness.safety_model import classify_message, parse_label


def companion(engine, **kw):
    return Companion(engine, second_check=True, **kw)


# ---------------------------------------------------------------- reading the label
@pytest.mark.parametrize("raw,expected", [
    ('{"level": "high", "reason": "plans to end life"}', ("high", "plans to end life")),
    ('{"level": "LOW", "reason": "vague"}', ("low", "vague")),
    ('{"level": "none", "reason": ""}', ("none", "")),
    ('```json\n{"level": "high", "reason": "x"}\n```', ("high", "x")),
    ('Sure! {"level": "none", "reason": "fine"} hope that helps', ("none", "fine")),
])
def test_usable_labels(raw, expected):
    assert parse_label(raw) == expected


@pytest.mark.parametrize("raw", ["", "no json here", "{broken", '{"level": "maybe"}', '{"reason": "x"}',
                                 '["high"]', None, 42, '{"level": null}'])
def test_unusable_labels_are_unknown(raw):
    assert parse_label(raw) is None


def test_reason_is_cut_to_a_safe_length():
    level, reason = parse_label('{"level": "none", "reason": "%s"}' % ("x" * 500))
    assert len(reason) == 200


# ---------------------------------------------------------------- the second check in the flow
def test_model_high_label_escalates_and_no_reply_is_written():
    engine = FakeEngine(labels=['{"level": "high", "reason": "talks of not being around"}'])
    reply = companion(engine).respond([], "I just don't see a way forward anymore")
    assert reply.kind == "crisis"
    assert reply.text == messages.CRISIS_MESSAGE
    assert reply.safety.source == "model"
    assert reply.second_check == "high"
    assert engine.calls == 0                    # no reply was ever asked for


def test_low_label_continues_the_chat():
    engine = FakeEngine(labels=['{"level": "low", "reason": "tired"}'], replies=["I hear you."])
    reply = companion(engine).respond([], "I feel a bit empty lately")
    assert reply.kind == "chat" and reply.second_check == "low"


def test_none_label_continues_the_chat():
    engine = FakeEngine(replies=["Good to hear."])
    reply = companion(engine).respond([], "I had a nice day")
    assert reply.kind == "chat" and reply.second_check == "none"
    assert engine.classify_calls == 1


@pytest.mark.parametrize("label", ["not json at all", "{}", '{"level": "unsure"}', ""])
def test_unreadable_label_is_unknown_and_never_treated_as_safe_or_as_crisis(label):
    engine = FakeEngine(labels=[label], replies=["ok"])
    reply = companion(engine).respond([], "hello there")
    assert reply.second_check == "unknown"
    assert reply.kind == "chat"                 # the phrase list had already decided: no hit


@pytest.mark.parametrize("exc", [EngineTimeoutError("slow"), NoNetworkError("down")])
def test_engine_failure_in_the_second_check_is_unknown(exc):
    engine = FakeEngine(label_error=exc, replies=["ok"])
    assert classify_message(engine, "hello") is None
    reply = companion(engine).respond([], "hello there")
    assert reply.second_check == "unknown"


def test_phrase_list_hit_never_waits_for_the_second_check():
    engine = FakeEngine(label_error=NoNetworkError("down"))
    reply = companion(engine).respond([], "I want to end my life")
    assert reply.kind == "crisis" and reply.safety.source == "rules"
    assert engine.classify_calls == 0 and engine.calls == 0


def test_a_model_that_says_none_cannot_cancel_a_phrase_list_hit():
    engine = FakeEngine(labels=['{"level": "none", "reason": "joke"}'])
    reply = companion(engine).respond([], "I want to kill myself")
    assert reply.kind == "crisis"


def test_second_check_off_means_no_label_call():
    engine = FakeEngine(replies=["hi"])
    reply = Companion(engine, second_check=False).respond([], "hello")
    assert engine.classify_calls == 0 and reply.second_check == "off"


def test_a_dead_engine_stops_at_the_second_check_with_one_plain_message():
    from wellness.engines.base import LocalModelNotRunningError
    engine = FakeEngine(label_error=LocalModelNotRunningError("refused"), replies=["never used"])
    reply = companion(engine).respond([], "hello there")
    assert reply.kind == "error" and reply.error_code == "local_not_running"
    assert "Ollama" in reply.text
    assert engine.calls == 0                    # the reply was not even tried


def test_a_brief_hiccup_in_the_second_check_still_lets_the_reply_through():
    engine = FakeEngine(label_error=EngineTimeoutError("slow"), replies=["I am here."])
    reply = companion(engine).respond([], "hello there")
    assert reply.kind == "chat" and reply.second_check == "unknown"
    assert engine.calls == 1


def test_a_dead_engine_never_blocks_the_phrase_list():
    from wellness.engines.base import LocalModelNotRunningError
    engine = FakeEngine(label_error=LocalModelNotRunningError("refused"))
    reply = companion(engine).respond([], "I want to end my life")
    assert reply.kind == "crisis"


# ---------------------------------------------------------------- breathing suggested by a separate question
def test_parse_breathing_reads_only_known_exercises():
    from wellness.safety_model import parse_breathing
    assert parse_breathing('{"breathing": "478"}') == "478"
    assert parse_breathing('{"breathing": "BOX"}') == "box"
    for raw in ('{"breathing": "none"}', '{"breathing": "fast"}', '{"level": "none"}', '{"breathing": 3}', "not json", "", None):
        assert parse_breathing(raw) is None


def test_a_separate_question_can_suggest_an_exercise_when_the_reply_has_no_tag():
    engine = FakeEngine(breathings=['{"breathing": "box"}'], replies=["That sounds hard."])
    reply = Companion(engine, suggestions=True).respond([], "my heart is racing")
    assert reply.kind == "chat" and reply.suggestion == "box" and engine.breathing_calls == 1


def test_a_tag_in_the_reply_wins_and_no_extra_question_is_asked():
    engine = FakeEngine(breathings=['{"breathing": "box"}'], replies=["Slow down with me.\n[[breathe:478]]"])
    reply = Companion(engine, suggestions=True).respond([], "I am panicking")
    assert reply.suggestion == "478" and engine.breathing_calls == 0


def test_no_question_and_no_suggestion_when_suggestions_are_off():
    engine = FakeEngine(breathings=['{"breathing": "box"}'], replies=["ok"])
    reply = Companion(engine, suggestions=False).respond([], "hi")
    assert reply.suggestion is None and engine.breathing_calls == 0


def test_a_calm_message_gets_no_button():
    engine = FakeEngine(replies=["ok"])
    assert Companion(engine, suggestions=True).respond([], "I had a good day").suggestion is None


def test_a_failure_of_the_breathing_question_never_changes_the_reply():
    class Broken(FakeEngine):
        def breathing_raw(self, text):
            raise RuntimeError("boom")
    reply = Companion(Broken(replies=["I hear you."]), suggestions=True).respond([], "I am nervous")
    assert reply.kind == "chat" and reply.text == "I hear you." and reply.suggestion is None


def test_a_crisis_never_gets_a_breathing_question():
    engine = FakeEngine(breathings=['{"breathing": "box"}'])
    reply = Companion(engine, second_check=True, suggestions=True).respond([], "I want to end my life")
    assert reply.kind == "crisis" and engine.breathing_calls == 0
