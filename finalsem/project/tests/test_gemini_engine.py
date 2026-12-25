import pytest
import requests

from wellness.engines.base import (BadResponseError, BadSetupError, EngineTimeoutError, InvalidKeyError,
                                   MissingKeyError, NoNetworkError, RateLimitError,
                                   ServiceBusyError)
from wellness.engines.gemini import GeminiEngine


class FakeResponse:
    def __init__(self, status=200, payload=None, text=""):
        self.status_code = status
        self._payload = payload
        self.text = text or str(payload)

    def json(self):
        if self._payload is None:
            raise ValueError("no json")
        return self._payload


class FakeSession:
    def __init__(self, response=None, raises=None):
        self.response, self.raises, self.sent = response, raises, None

    def post(self, url, headers=None, json=None, timeout=None):
        self.sent = {"url": url, "headers": headers, "json": json, "timeout": timeout}
        if self.raises:
            raise self.raises
        return self.response


def ok(text):
    return FakeResponse(200, {"candidates": [{"content": {"parts": [{"text": text}]}}]})


def engine(session, key="k"):
    return GeminiEngine(key, "gemini-test", 5, session)


MSGS = [{"role": "assistant", "content": "Hello. How are you feeling today?"},
        {"role": "user", "content": "tired"}]


def test_successful_reply_and_request_shape():
    s = FakeSession(ok("  I hear you.  "))
    assert engine(s).reply(MSGS, "SYSTEM") == "I hear you."
    body = s.sent["json"]
    assert body["systemInstruction"]["parts"][0]["text"] == "SYSTEM"
    assert s.sent["headers"]["x-goog-api-key"] == "k"
    assert "gemini-test:generateContent" in s.sent["url"]
    assert s.sent["timeout"] == 5


def test_key_is_never_put_in_the_url():
    s = FakeSession(ok("hi"))
    engine(s, key="SECRET").reply(MSGS, "S")
    assert "SECRET" not in s.sent["url"]


def test_conversation_starts_with_a_user_turn():
    s = FakeSession(ok("hi"))
    engine(s).reply(MSGS, "S")
    assert s.sent["json"]["contents"][0]["role"] == "user"


def test_missing_key():
    with pytest.raises(MissingKeyError):
        engine(FakeSession(ok("x")), key="").reply(MSGS, "S")


@pytest.mark.parametrize("status,exc", [(401, InvalidKeyError), (403, InvalidKeyError),
                                        (429, RateLimitError), (500, ServiceBusyError),
                                        (503, ServiceBusyError), (404, BadSetupError),
                                        (418, BadResponseError)])
def test_status_codes(status, exc):
    with pytest.raises(exc):
        engine(FakeSession(FakeResponse(status, text="x"))).reply(MSGS, "S")


def test_bad_key_reported_as_400():
    r = FakeResponse(400, text='{"error": {"message": "API key not valid. Please pass a valid API key."}}')
    with pytest.raises(InvalidKeyError):
        engine(FakeSession(r)).reply(MSGS, "S")


def test_network_errors():
    with pytest.raises(EngineTimeoutError):
        engine(FakeSession(raises=requests.Timeout("slow"))).reply(MSGS, "S")
    with pytest.raises(NoNetworkError):
        engine(FakeSession(raises=requests.ConnectionError("down"))).reply(MSGS, "S")


@pytest.mark.parametrize("payload", [{}, {"candidates": []}, {"candidates": [{"finishReason": "SAFETY"}]},
                                     {"candidates": [{"content": {"parts": [{"text": "  "}]}}]}])
def test_replies_without_text_are_bad_responses(payload):
    with pytest.raises(BadResponseError):
        engine(FakeSession(FakeResponse(200, payload))).reply(MSGS, "S")
