"""Timestamped log file. It records events, never what the person typed."""
from __future__ import annotations

import logging
from pathlib import Path

_CONFIGURED = False


def get_logger(log_path: Path | None = None) -> logging.Logger:
    """Return the app logger, writing to app.log once configured."""
    global _CONFIGURED
    logger = logging.getLogger("wellness")
    if not _CONFIGURED:
        logger.setLevel(logging.INFO)
        if log_path is not None:
            handler = logging.FileHandler(log_path, encoding="utf-8")
            handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
            logger.addHandler(handler)
        logger.propagate = False
        _CONFIGURED = True
    return logger
