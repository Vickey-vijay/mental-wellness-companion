"""Whole-screen tests: the real app.py is run with Streamlit's test harness and the stand-in engine."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")


@pytest.fixture()
def app(monkeypatch):
    monkeypatch.setenv("WELLNESS_ENGINE", "fake")
    import streamlit as st
    st.cache_resource.clear()
    at = AppTest.from_file(APP, default_timeout=20).run()
    assert not at.exception
    return at


def accept(at):
    at.button[0].click().run()
    assert not at.exception
    return at


def all_text(at):
    parts = ([m.value for m in at.markdown] + [w.value for w in at.warning]
             + [i.value for i in at.info] + [c.value for c in at.caption])
    return "\n".join(parts)


def test_first_use_notice_must_be_accepted(app):
    assert "not a counsellor" in all_text(app)
    assert not app.chat_input                       # no chat until accepted
    accept(app)
    assert app.chat_input


def test_opening_question_and_always_visible_buttons(app):
    accept(app)
    assert "How are you feeling today?" in all_text(app)
    labels = [b.label for b in app.button]
    assert "Breathe" in labels and "Get help now" in labels


def test_normal_chat_gets_a_reply(app):
    accept(app)
    app.chat_input[0].set_value("I had a rough day at work").run()
    assert not app.exception
    text = all_text(app)
    assert "I had a rough day at work" in text
    assert "I'm here and listening" in text


def test_crisis_shows_helplines_and_holds_the_chat(app):
    accept(app)
    app.chat_input[0].set_value("I want to end my life").run()
    assert not app.exception
    text = all_text(app)
    assert "14416" in text and "112" in text
    assert "I'm here and listening" not in text      # the engine was not asked
    assert app.chat_input[0].disabled
    assert "I'm okay, continue" in [b.label for b in app.button]


def test_continue_after_crisis_enables_the_chat_again(app):
    accept(app)
    app.chat_input[0].set_value("I want to end my life").run()
    next(b for b in app.button if b.label == "I'm okay, continue").click().run()
    assert not app.chat_input[0].disabled


def test_help_button_opens_the_helpline_list_and_back_returns(app):
    accept(app)
    app.button(key="btn_help").click().run()
    assert "People you can call" in all_text(app)
    assert "Tele-MANAS" in all_text(app)
    app.button(key="back_from_help").click().run()
    assert app.chat_input


def test_breathe_view_offers_three_exercises_and_one_two_three_minutes(app):
    accept(app)
    app.button(key="btn_breathe").click().run()
    assert not app.exception
    assert "Box breathing" in all_text(app)
    assert "dizzy" in all_text(app)
    assert list(app.radio[0].options) == ["Box breathing", "4-7-8 breathing", "Slow paced breathing"]
    assert list(app.radio[1].options) == ["1 minute", "2 minutes", "3 minutes"]


def test_choosing_another_exercise_changes_the_description(app):
    accept(app)
    app.button(key="btn_breathe").click().run()
    app.radio[0].set_value("478").run()
    assert not app.exception
    assert "4-7-8 breathing" in all_text(app)
    assert "hold for seven" in all_text(app)


def test_notice_says_messages_stay_on_the_laptop(app):
    assert "Everything runs on this laptop" in all_text(app)


@pytest.fixture()
def suggesting_app(monkeypatch):
    from wellness.engines.fake import FakeEngine
    import wellness.engines as engines
    import streamlit as st
    monkeypatch.setenv("WELLNESS_ENGINE", "fake")
    monkeypatch.setattr(engines, "build_engine",
                        lambda settings: FakeEngine(replies=["That sounds like a lot. Let's slow down.\n[[breathe:478]]"]))
    st.cache_resource.clear()
    at = AppTest.from_file(APP, default_timeout=20).run()
    assert not at.exception
    return at


def test_suggestion_button_opens_the_suggested_exercise(suggesting_app):
    app = suggesting_app
    accept(app)
    app.chat_input[0].set_value("my heart is racing before the exam").run()
    assert not app.exception
    assert "[[" not in all_text(app)
    button = next(b for b in app.button if b.label == "Try 4-7-8 breathing")
    button.click().run()
    assert not app.exception
    assert app.radio[0].value == "478"
    assert "hold for seven" in all_text(app)


def test_help_is_reachable_from_every_view(app):
    accept(app)
    for key in ("btn_breathe", "btn_help"):
        app.button(key=key).click().run()
        assert "Get help now" in [b.label for b in app.button]


def test_a_misspelt_engine_setting_shows_a_plain_message(monkeypatch):
    import streamlit as st
    monkeypatch.setenv("WELLNESS_ENGINE", "gemnii")
    st.cache_resource.clear()
    at = AppTest.from_file(APP, default_timeout=20).run()
    assert not at.exception
    assert any("ollama, gemini or fake" in e.value for e in at.error)
    assert not at.chat_input
