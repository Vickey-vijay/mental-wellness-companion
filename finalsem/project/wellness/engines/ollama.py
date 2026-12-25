"""Local reply engine: a small model running on this laptop through Ollama. No internet, no key."""
from __future__ import annotations

import requests

from ..prompts import BREATHING_PROMPT, CLASSIFIER_PROMPT
from .base import (BadResponseError, Engine, EngineTimeoutError, LocalModelMissingError,
                   LocalModelNotRunningError, ServiceBusyError)


LABEL_TIMEOUT_SECONDS = 30.0


class OllamaEngine(Engine):
    name = "ollama"

    def __init__(self, model: str, base_url: str = "http://127.0.0.1:11434",
                 timeout: float = 120.0, session=None):
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = session or requests.Session()

    def _chat(self, messages: list[dict], system: str, json_mode: bool = False,
              temperature: float = 0.7, num_predict: int = 220, timeout: float | None = None) -> str:
        body = {
            "model": self.model,
            "stream": False,
            "keep_alive": "10m",            # keep the model in memory between messages
            "messages": [{"role": "system", "content": system}] + list(messages),
            "options": {"temperature": temperature, "num_predict": num_predict},
        }
        if json_mode:
            body["format"] = "json"
        try:
            response = self.session.post(f"{self.base_url}/api/chat", json=body,
                                         timeout=timeout if timeout is not None else self.timeout)
        except requests.Timeout as exc:
            raise EngineTimeoutError(str(exc)) from exc
        except requests.ConnectionError as exc:
            raise LocalModelNotRunningError(str(exc)) from exc
        return self._parse(response)

    @staticmethod
    def _parse(response) -> str:
        status = response.status_code
        if status == 404:
            raise LocalModelMissingError("model not downloaded")
        if status >= 500:
            raise ServiceBusyError(f"HTTP {status}")
        if status != 200:
            raise BadResponseError(f"HTTP {status}")   # never log the body: it could echo the message
        try:
            text = response.json()["message"]["content"].strip()
        except (KeyError, ValueError, TypeError, AttributeError) as exc:
            raise BadResponseError("no text in the reply") from exc
        if not text:
            raise BadResponseError("empty reply")
        return text

    def reply(self, messages: list[dict], system: str) -> str:
        return self._chat(messages, system)

    def classify_raw(self, text: str) -> str:
        # Strict JSON and no randomness: the label should not change from run to run.
        # A short wait: if the label does not arrive, it is "unknown" and the phrase list has decided.
        return self._chat([{"role": "user", "content": text}], CLASSIFIER_PROMPT,
                          json_mode=True, temperature=0.0, num_predict=80,
                          timeout=min(self.timeout, LABEL_TIMEOUT_SECONDS))

    def breathing_raw(self, text: str) -> str:
        return self._chat([{"role": "user", "content": text}], BREATHING_PROMPT,
                          json_mode=True, temperature=0.0, num_predict=40,
                          timeout=min(self.timeout, LABEL_TIMEOUT_SECONDS))
