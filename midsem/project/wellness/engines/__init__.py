"""Reply engines."""
from __future__ import annotations

from ..config import Settings
from .base import Engine
from .fake import FakeEngine
from .gemini import GeminiEngine


def build_engine(settings: Settings) -> Engine:
    """Choose the engine named in the settings."""
    if settings.engine == "fake":
        return FakeEngine()
    return GeminiEngine(settings.gemini_api_key, settings.gemini_model, settings.request_timeout)
