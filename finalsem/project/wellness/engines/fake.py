"""A stand-in engine for tests and for screenshots taken without a model.

It never calls the internet. It counts its calls so that tests can prove the
model was not asked when the safety check fired.
"""
from __future__ import annotations

from .base import Engine, EngineError

DEFAULT_LABEL = '{"level": "none", "reason": "stand-in engine"}'


class FakeEngine(Engine):
    name = "fake"

    def __init__(self, replies: list[str] | None = None, error: EngineError | None = None,
                 labels: list[str] | None = None, label_error: EngineError | None = None,
                 breathings: list[str] | None = None):
        self.replies = list(replies) if replies else []
        self.error = error
        self.labels = list(labels) if labels else []
        self.label_error = label_error
        self.breathings = list(breathings) if breathings else []
        self.breathing_calls = 0
        self.calls = 0
        self.classify_calls = 0
        self.last_messages: list[dict] = []
        self.last_system = ""

    def reply(self, messages: list[dict], system: str) -> str:
        self.calls += 1
        self.last_messages = messages
        self.last_system = system
        if self.error is not None:
            raise self.error
        if self.replies:
            return self.replies.pop(0)
        return ("That sounds like a lot to carry. I'm here and listening. "
                "What has been weighing on you most today?")

    def classify_raw(self, text: str) -> str:
        self.classify_calls += 1
        if self.label_error is not None:
            raise self.label_error
        if self.labels:
            return self.labels.pop(0)
        return DEFAULT_LABEL

    def breathing_raw(self, text: str) -> str:
        self.breathing_calls += 1
        if self.breathings:
            return self.breathings.pop(0)
        return '{"breathing": "none"}'
