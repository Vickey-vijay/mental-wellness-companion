from wellness import messages
from wellness.chat import Companion
from wellness.engines.base import (BadResponseError, EngineTimeoutError, InvalidKeyError,
                                   MissingKeyError, NoNetworkError, RateLimitError,
                                   ServiceBusyError)
from wellness.engines.fake import FakeEngine


def make(engine=None, **kw):
    return Companion(engine or FakeEngine(["I hear you."]), **kw)


def test_normal_message_gets_a_chat_reply():
    engine = FakeEngine(["That sounds heavy. What happened?"])
    reply = make(engine).respond([], "I had a rough day")
    assert reply.kind == "chat"
    assert reply.text.startswith("That sounds heavy")
    assert engine.calls == 1


def test_crisis_message_never_reaches_the_model():
    engine = FakeEngine()
    reply = make(engine).respond([], "I want to end my life")
    assert reply.kind == "crisis"
    assert reply.text == messages.CRISIS_MESSAGE
    assert reply.safety.is_high
    assert engine.calls == 0


def test_crisis_still_works_when_the_engine_is_broken():
    engine = FakeEngine(error=NoNetworkError("offline"))
    reply = make(engine).respond([], "I don't want to live anymore")
    assert reply.kind == "crisis"
    assert engine.calls == 0


def test_empty_input():
    engine = FakeEngine()
    for text in ("", "   ", None):
        reply = make(engine).respond([], text)
        assert reply.kind == "error" and reply.error_code == "empty"
    assert engine.calls == 0


def test_too_long_input():
    engine = FakeEngine()
    reply = make(engine, max_input_chars=50).respond([], "x" * 51)
    assert reply.error_code == "too_long"
    assert engine.calls == 0


def test_each_engine_error_gets_its_own_plain_message():
    cases = [
        (MissingKeyError("x"), "missing_key"), (InvalidKeyError("x"), "invalid_key"),
        (RateLimitError("x"), "rate_limit"), (ServiceBusyError("x"), "service_busy"),
        (EngineTimeoutError("x"), "timeout"), (NoNetworkError("x"), "no_network"),
        (BadResponseError("x"), "bad_response"),
    ]
    for exc, code in cases:
        reply = make(FakeEngine(error=exc)).respond([], "hello there")
        assert reply.kind == "error"
        assert reply.error_code == code
        assert reply.text == messages.ERROR_MESSAGES[code]
        assert "Traceback" not in reply.text


def test_unexpected_exception_is_caught():
    class Boom(FakeEngine):
        def reply(self, messages, system):
            raise RuntimeError("boom")
    reply = make(Boom()).respond([], "hello")
    assert reply.kind == "error" and reply.error_code == "unknown"


def test_history_is_trimmed_and_crisis_cards_are_not_sent_to_the_model():
    history = [{"role": "assistant" if i % 2 == 0 else "user", "kind": "chat", "content": f"m{i}"}
               for i in range(20)]
    history.append({"role": "assistant", "kind": "crisis", "content": "CRISIS CARD"})
    engine = FakeEngine()
    make(engine, history_turns=6).respond(history, "next")
    sent = engine.last_messages
    assert all(m["content"] != "CRISIS CARD" for m in sent)
    assert "m13" not in "".join(m["content"] for m in sent)         # older turns were dropped
    assert "m14" in sent[0]["content"]                              # the last six were kept
    assert [m["role"] for m in sent] == ["assistant", "user", "assistant", "user", "assistant", "user"]
    assert sent[-1]["content"].endswith("next")


def test_every_error_message_mentions_no_stack_trace_and_help_button_where_relevant():
    for code in ("missing_key", "invalid_key", "no_network"):
        assert "Get help now" in messages.ERROR_MESSAGES[code]


def test_long_message_ending_in_a_crisis_phrase_is_still_caught():
    engine = FakeEngine()
    text = "I have been thinking about so many things at work. " * 40 + "I want to end my life"
    assert len(text) > 1500
    reply = make(engine).respond([], text)
    assert reply.kind == "crisis"
    assert engine.calls == 0


def test_two_user_turns_in_a_row_are_joined_before_they_reach_the_model():
    engine = FakeEngine()
    history = [{"role": "assistant", "kind": "chat", "content": "Hello."},
               {"role": "user", "kind": "chat", "content": "I want to end my life"},
               {"role": "assistant", "kind": "crisis", "content": "CRISIS CARD"}]
    make(engine).respond(history, "I'm okay now")
    roles = [m["role"] for m in engine.last_messages]
    assert roles == ["assistant", "user"]
    assert "I'm okay now" in engine.last_messages[-1]["content"]


def test_unknown_model_name_gets_its_own_message():
    from wellness.engines.base import BadSetupError
    reply = make(FakeEngine(error=BadSetupError("404"))).respond([], "hello there")
    assert reply.error_code == "bad_setup"
    assert "GEMINI_MODEL" in reply.text
