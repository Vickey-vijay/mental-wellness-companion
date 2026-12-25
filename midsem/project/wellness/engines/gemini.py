"""Hosted reply engine: Google Gemini through its REST API."""
from __future__ import annotations

import requests

from .base import (BadResponseError, BadSetupError, Engine, EngineTimeoutError, InvalidKeyError,
                   MissingKeyError, NoNetworkError, RateLimitError, ServiceBusyError)

API_ROOT = "https://generativelanguage.googleapis.com/v1beta/models"


class GeminiEngine(Engine):
    name = "gemini"

    def __init__(self, api_key: str, model: str, timeout: float = 30.0, session=None):
        self.api_key = api_key
        self.model = model
        self.timeout = timeout
        self.session = session or requests.Session()

    def _body(self, messages: list[dict], system: str) -> dict:
        # The service wants the conversation to start with the person's turn, so the
        # app's own opening question is left out of what is sent.
        turns = list(messages)
        while turns and turns[0]["role"] == "assistant":
            turns.pop(0)
        contents = [
            {"role": "model" if m["role"] == "assistant" else "user",
             "parts": [{"text": m["content"]}]}
            for m in turns
        ]
        return {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": contents,
            "generationConfig": {
                "temperature": 0.7,
                "maxOutputTokens": 400,
                # Short, direct replies do not need hidden "thinking" tokens.
                "thinkingConfig": {"thinkingBudget": 0},
            },
        }

    def reply(self, messages: list[dict], system: str) -> str:
        if not self.api_key:
            raise MissingKeyError("no GEMINI_API_KEY")
        url = f"{API_ROOT}/{self.model}:generateContent"
        try:
            response = self.session.post(
                url,
                headers={"x-goog-api-key": self.api_key, "Content-Type": "application/json"},
                json=self._body(messages, system),
                timeout=self.timeout,
            )
        except requests.Timeout as exc:
            raise EngineTimeoutError(str(exc)) from exc
        except requests.ConnectionError as exc:
            raise NoNetworkError(str(exc)) from exc
        return self._parse(response)

    @staticmethod
    def _parse(response) -> str:
        status = response.status_code
        if status in (401, 403):
            raise InvalidKeyError(f"HTTP {status}")
        if status == 400 and "API key" in response.text:
            raise InvalidKeyError("HTTP 400, key not valid")
        if status == 429:
            raise RateLimitError("HTTP 429")
        if status >= 500:
            raise ServiceBusyError(f"HTTP {status}")
        if status == 404:
            raise BadSetupError("model name not found")
        if status != 200:
            raise BadResponseError(f"HTTP {status}")   # never log the body: it could echo the message
        try:
            parts = response.json()["candidates"][0]["content"]["parts"]
            text = "".join(p.get("text", "") for p in parts).strip()
        except (KeyError, IndexError, ValueError, TypeError) as exc:
            raise BadResponseError("no text in the reply") from exc
        if not text:
            raise BadResponseError("empty reply")
        return text
