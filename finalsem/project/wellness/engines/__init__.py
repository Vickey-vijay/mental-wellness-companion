"""Reply engines."""
from __future__ import annotations

from ..config import Settings
from .base import Engine
from .fake import FakeEngine
from .gemini import GeminiEngine
from .ollama import OllamaEngine


def build_engine(settings: Settings) -> Engine:
    """Choose the engine named in the settings: ollama (default), gemini or fake."""
    if settings.engine == "fake":
        return FakeEngine()
    if settings.engine == "gemini":
        return GeminiEngine(settings.gemini_api_key, settings.gemini_model, settings.request_timeout)
    if settings.engine == "ollama":
        return OllamaEngine(settings.ollama_model, settings.ollama_url, settings.request_timeout)
    raise ValueError(f"WELLNESS_ENGINE must be ollama, gemini or fake, not \"{settings.engine}\". Check the .env file.")
