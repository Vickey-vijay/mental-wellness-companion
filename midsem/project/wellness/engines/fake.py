"""A stand-in engine for tests and for screenshots taken without a key.

It never calls the internet. It counts its calls so that tests can prove the
model was not asked when the safety check fired.
"""
from __future__ import annotations

from .base import Engine, EngineError


class FakeEngine(Engine):
    name = "fake"

    def __init__(self, replies: list[str] | None = None, error: EngineError | None = None):
        self.replies = list(replies) if replies else []
        self.error = error
        self.calls = 0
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
