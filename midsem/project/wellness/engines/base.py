"""The common shape of a reply engine, and the errors an engine can raise."""
from __future__ import annotations

from abc import ABC, abstractmethod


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


class Engine(ABC):
    """Anything that can write a reply to a conversation."""

    name = "engine"

    @abstractmethod
    def reply(self, messages: list[dict], system: str) -> str:
        """Return the reply text. `messages` are {"role": "user"|"assistant", "content": str}."""
