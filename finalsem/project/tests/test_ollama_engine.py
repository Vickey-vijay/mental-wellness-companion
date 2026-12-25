import pytest
import requests

from wellness.engines.base import (BadResponseError, EngineTimeoutError, LocalModelMissingError,
                                   LocalModelNotRunningError, ServiceBusyError)
from wellness.engines.ollama import OllamaEngine
from wellness.prompts import CLASSIFIER_PROMPT


class Resp:
    def __init__(self, status=200, payload=None, text=""):
        self.status_code, self._payload, self.text = status, payload, text

    def json(self):
        if self._payload is None:
            raise ValueError("no json")
        return self._payload


class Session:
    def __init__(self, resp=None, raises=None):
        self.resp, self.raises, self.sent = resp, raises, None

    def post(self, url, json=None, timeout=None):
        self.sent = {"url": url, "json": json, "timeout": timeout}
        if self.raises:
            raise self.raises
        return self.resp


def ok(text):
    return Resp(200, {"message": {"role": "assistant", "content": text}})


def engine(session):
    return OllamaEngine("llama3.2:3b", "http://127.0.0.1:11434/", 7, session)


MSGS = [{"role": "user", "content": "tired"}]


def test_reply_request_shape_and_parsing():
    s = Session(ok("  I hear you.  "))
    assert engine(s).reply(MSGS, "SYSTEM") == "I hear you."
    body = s.sent["json"]
    assert s.sent["url"] == "http://127.0.0.1:11434/api/chat"
    assert body["model"] == "llama3.2:3b" and body["stream"] is False
    assert body["messages"][0] == {"role": "system", "content": "SYSTEM"}
    assert body["messages"][1] == MSGS[0]
    assert "format" not in body
    assert s.sent["timeout"] == 7


def test_classify_asks_for_strict_json_and_no_randomness():
    s = Session(ok('{"level": "none", "reason": "x"}'))
    assert engine(s).classify_raw("hello") == '{"level": "none", "reason": "x"}'
    body = s.sent["json"]
    assert body["format"] == "json"
    assert body["options"]["temperature"] == 0.0
    assert body["messages"][0]["content"] == CLASSIFIER_PROMPT


def test_nothing_leaves_the_laptop():
    s = Session(ok("x"))
    engine(s).reply(MSGS, "S")
    assert s.sent["url"].startswith("http://127.0.0.1")


def test_server_not_running():
    with pytest.raises(LocalModelNotRunningError):
        engine(Session(raises=requests.ConnectionError("refused"))).reply(MSGS, "S")


def test_slow_model():
    with pytest.raises(EngineTimeoutError):
        engine(Session(raises=requests.Timeout("slow"))).reply(MSGS, "S")


def test_model_not_downloaded():
    with pytest.raises(LocalModelMissingError):
        engine(Session(Resp(404, text='{"error":"model not found"}'))).reply(MSGS, "S")


@pytest.mark.parametrize("status,exc", [(500, ServiceBusyError), (503, ServiceBusyError), (400, BadResponseError)])
def test_other_statuses(status, exc):
    with pytest.raises(exc):
        engine(Session(Resp(status, text="x"))).reply(MSGS, "S")


@pytest.mark.parametrize("payload", [{}, {"message": {}}, {"message": {"content": "  "}}, {"message": None}])
def test_replies_without_text(payload):
    with pytest.raises(BadResponseError):
        engine(Session(Resp(200, payload))).reply(MSGS, "S")


def test_the_label_call_waits_less_than_the_reply_call():
    s = Session(ok('{"level": "none", "reason": "x"}'))
    e = OllamaEngine("llama3.2:3b", "http://127.0.0.1:11434", 120, s)
    e.reply(MSGS, "S")
    assert s.sent["timeout"] == 120
    e.classify_raw("hello")
    assert s.sent["timeout"] == 30.0
