import dataclasses

import pytest

from wellness.config import load_settings
from wellness.engines import build_engine
from wellness.engines.fake import FakeEngine
from wellness.engines.gemini import GeminiEngine
from wellness.engines.ollama import OllamaEngine


def make(name):
    return build_engine(dataclasses.replace(load_settings(), engine=name))


def test_each_known_engine_name_builds_its_engine():
    assert isinstance(make("ollama"), OllamaEngine)
    assert isinstance(make("gemini"), GeminiEngine)
    assert isinstance(make("fake"), FakeEngine)


def test_a_misspelt_engine_name_is_an_error_not_a_silent_choice():
    with pytest.raises(ValueError) as exc:
        make("gemnii")
    assert "ollama, gemini or fake" in str(exc.value)


def test_unexpected_errors_are_logged_by_type_only():
    import logging
    from wellness.chat import Companion

    class Boom(FakeEngine):
        def reply(self, messages, system):
            raise RuntimeError("secret person text")

    seen = []

    class Collect(logging.Handler):
        def emit(self, record):
            seen.append(record.getMessage())

    logger = logging.getLogger("wellness-test-boom")
    logger.setLevel(logging.INFO)
    logger.addHandler(Collect())
    Companion(Boom(), logger=logger).respond([], "hello there")
    logged = " ".join(seen)
    assert "RuntimeError" in logged and "secret person text" not in logged
