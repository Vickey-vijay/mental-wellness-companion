"""Settings read from the environment and from the .env file in the project folder."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_DIR = Path(__file__).resolve().parent.parent


def _flag(name: str, default: str = "on") -> bool:
    return os.getenv(name, default).strip().lower() in ("1", "on", "true", "yes")


@dataclass(frozen=True)
class Settings:
    engine: str                 # "ollama" (default), "gemini" or "fake" (stand-in for tests and demos)
    ollama_model: str
    ollama_url: str
    gemini_api_key: str
    gemini_model: str
    request_timeout: float      # seconds
    history_turns: int          # how many earlier messages are sent to the model
    max_input_chars: int
    second_check: bool          # model-based safety check after the phrase list
    suggestions: bool           # let the chat suggest a breathing exercise
    log_path: Path


def load_settings() -> Settings:
    """Read settings. A missing .env file is fine; defaults apply."""
    load_dotenv(PROJECT_DIR / ".env")
    return Settings(
        engine=os.getenv("WELLNESS_ENGINE", "ollama").strip().lower(),
        ollama_model=os.getenv("OLLAMA_MODEL", "llama3.2:3b").strip(),
        ollama_url=os.getenv("OLLAMA_URL", "http://127.0.0.1:11434").strip(),
        gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite").strip(),
        request_timeout=float(os.getenv("REQUEST_TIMEOUT_SECONDS", "120")),
        history_turns=int(os.getenv("HISTORY_TURNS", "8")),
        max_input_chars=int(os.getenv("MAX_INPUT_CHARS", "1500")),
        second_check=_flag("WELLNESS_SECOND_CHECK", "on"),
        suggestions=_flag("WELLNESS_SUGGESTIONS", "on"),
        log_path=Path(os.getenv("WELLNESS_LOG_PATH", str(PROJECT_DIR / "app.log"))),
    )
