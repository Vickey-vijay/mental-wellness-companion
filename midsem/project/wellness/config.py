"""Settings read from the environment and from the .env file in the project folder."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_DIR = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Settings:
    engine: str                 # "gemini" or "fake" (stand-in used for tests and demos)
    gemini_api_key: str
    gemini_model: str
    request_timeout: float      # seconds
    history_turns: int          # how many earlier messages are sent to the model
    max_input_chars: int
    log_path: Path


def load_settings() -> Settings:
    """Read settings. A missing .env file is fine; defaults apply."""
    load_dotenv(PROJECT_DIR / ".env")
    return Settings(
        engine=os.getenv("WELLNESS_ENGINE", "gemini").strip().lower(),
        gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite").strip(),
        request_timeout=float(os.getenv("REQUEST_TIMEOUT_SECONDS", "30")),
        history_turns=int(os.getenv("HISTORY_TURNS", "8")),
        max_input_chars=int(os.getenv("MAX_INPUT_CHARS", "1500")),
        log_path=Path(os.getenv("WELLNESS_LOG_PATH", str(PROJECT_DIR / "app.log"))),
    )
