"""The common shape of a reply engine, and the errors an engine can raise."""
from __future__ import annotations

from abc import ABC, abstractmethod

from ..prompts import BREATHING_PROMPT, CLASSIFIER_PROMPT


class EngineError(Exception):
    """A problem with the reply engine. `code` picks the plain-English message."""

    code = "unknown"


class MissingKeyError(EngineError):
    code = "missing_key"


class InvalidKeyError(EngineError):
    code = "invalid_key"


class RateLimitError(EngineError):
    code = "rate_limit"


class ServiceBusyError(EngineError):
    code = "service_busy"


class EngineTimeoutError(EngineError):
    code = "timeout"


class NoNetworkError(EngineError):
    code = "no_network"


class BadResponseError(EngineError):
    code = "bad_response"


class BadSetupError(EngineError):
    """The service refused the settings, for example a model name that does not exist."""

    code = "bad_setup"


class LocalModelNotRunningError(EngineError):
    code = "local_not_running"


class LocalModelMissingError(EngineError):
    code = "local_model_missing"


class Engine(ABC):
    """Anything that can write a reply to a conversation."""

    name = "engine"

    @abstractmethod
    def reply(self, messages: list[dict], system: str) -> str:
        """Return the reply text. `messages` are {"role": "user"|"assistant", "content": str}."""

    def classify_raw(self, text: str) -> str:
        """Ask the model to label one message for the second safety check. Returns the raw text.

        The default asks through `reply`; an engine may override it to force strict JSON.
        """
        return self.reply([{"role": "user", "content": text}], CLASSIFIER_PROMPT)

    def breathing_raw(self, text: str) -> str:
        """Ask the model which breathing exercise would help, as JSON. Returns the raw text."""
        return self.reply([{"role": "user", "content": text}], BREATHING_PROMPT)
