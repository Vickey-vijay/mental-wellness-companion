"""Wellness companion: the Streamlit screen.

Three views share one page: the chat, the breathing exercise and the helpline list.
The Breathe and Get help now buttons are always on screen.
"""
from __future__ import annotations

import streamlit as st

from wellness import breathing, messages
from wellness.breathing_ui import breathing_circle
from wellness.chat import Companion
from wellness.config import load_settings
from wellness.engines import build_engine
from wellness.helplines import load_helplines
from wellness.logging_setup import get_logger

st.set_page_config(page_title=messages.APP_TITLE, page_icon=None, layout="centered")


st.markdown(
    """
    <style>
      .block-container { max-width: 760px; padding-top: 2.2rem; }
      [data-testid="stChatMessage"] p { font-family: Georgia, "Times New Roman", serif; font-size: 1.06rem; line-height: 1.55; }
      [data-testid="stChatMessageAvatarUser"], [data-testid="stChatMessageAvatarAssistant"] { display: none; }
      h1, h2, h3 { font-family: Georgia, "Times New Roman", serif; font-weight: 600; }
      .helpline-number a { font-size: 1.5rem; font-weight: 600; text-decoration: none; color: #2F6F6B; }
      .small-note { color: #5b6b70; font-size: 0.9rem; }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def get_companion() -> tuple[Companion, str]:
    settings = load_settings()
    logger = get_logger(settings.log_path)
    engine = build_engine(settings)
    companion = Companion(engine, settings.history_turns, settings.max_input_chars, logger,
                          second_check=settings.second_check, suggestions=settings.suggestions)
    return companion, engine.name


try:
    companion, engine_name = get_companion()
except ValueError as exc:      # a mistyped setting: say so plainly instead of showing an error page
    st.error(str(exc))
    st.stop()
helplines, helplines_checked = load_helplines()


# ---------------------------------------------------------------- state
def init_state() -> None:
    defaults = {
        "accepted": False,
        "view": "chat",
        "messages": [],
        "crisis_hold": False,
        "run_id": 0,
        "minutes": breathing.DEFAULT_MINUTES,
        "exercise_key": breathing.ENABLED[0],
        "exercise_done": False,
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)
    if not st.session_state.messages:
        st.session_state.messages.append(
            {"role": "assistant", "kind": "chat", "content": messages.OPENING_QUESTION})


def go(view: str) -> None:
    st.session_state.view = view
    st.session_state.exercise_done = False


def start_exercise(key: str) -> None:
    """Open the breathing view on a chosen exercise (used by the suggestion button)."""
    st.session_state.exercise_key = key
    st.session_state.run_id += 1
    go("breathe")


def back_to_chat(after_exercise: bool = False) -> None:
    st.session_state.view = "chat"
    if after_exercise:
        st.session_state.messages.append(
            {"role": "assistant", "kind": "chat", "content": messages.AFTER_EXERCISE})
    st.session_state.exercise_done = False


def release_crisis_hold() -> None:
    st.session_state.crisis_hold = False


init_state()


# ---------------------------------------------------------------- pieces
def show_helplines() -> None:
    for line in helplines:
        with st.container(border=True):
            left, right = st.columns([3, 2])
            with left:
                st.markdown(f"**{line.name}**  \n<span class='small-note'>{line.operator}</span>",
                            unsafe_allow_html=True)
                st.markdown(f"<span class='small-note'>{line.hours}. {line.note}</span>",
                            unsafe_allow_html=True)
            with right:
                extra = f"<br><span class='small-note'>or {line.alt_number}</span>" if line.alt_number else ""
                st.markdown(f"<div class='helpline-number'><a href='tel:{line.tel}'>{line.number}</a>{extra}</div>",
                            unsafe_allow_html=True)
    st.caption(f"Numbers last checked {helplines_checked}.")


def show_message(msg: dict, is_last: bool, index: int) -> None:
    with st.chat_message(msg["role"]):
        if msg["kind"] == "crisis":
            st.markdown(msg["content"])
            show_helplines()
        elif msg["kind"] == "error":
            st.warning(msg["content"])
        else:
            st.markdown(msg["content"])
            key = msg.get("suggestion")
            if key and is_last and not st.session_state.crisis_hold:
                exercise = breathing.EXERCISES[key]
                st.button(f"Try {exercise.name.lower()}", key=f"suggest_{index}",
                          on_click=start_exercise, args=(key,))


def handle_input(text: str) -> None:
    history = list(st.session_state.messages)
    st.session_state.messages.append({"role": "user", "kind": "chat", "content": text})
    with st.spinner("Thinking about what you said"):
        reply = companion.respond(history, text)
    st.session_state.messages.append({"role": "assistant", "kind": reply.kind, "content": reply.text,
                                      "suggestion": reply.suggestion})
    if reply.kind == "crisis":
        st.session_state.crisis_hold = True


# ---------------------------------------------------------------- first-use notice
if not st.session_state.accepted:
    st.markdown(f"## {messages.APP_TITLE}")
    st.info(messages.first_use_notice(engine_name))
    if st.button("I understand, continue", type="primary"):
        st.session_state.accepted = True
        st.rerun()
    st.stop()

# ---------------------------------------------------------------- header, always visible
title_col, breathe_col, help_col = st.columns([4, 1.4, 2])
with title_col:
    st.markdown(f"## {messages.APP_TITLE}")
    if engine_name == "ollama":
        st.caption("Runs on this laptop. Nothing is sent over the internet.")
with breathe_col:
    st.button(messages.BREATHE_BUTTON, key="btn_breathe", on_click=go, args=("breathe",), width="stretch")
with help_col:
    st.button(messages.HELP_BUTTON, key="btn_help", on_click=go, args=("help",), type="primary", width="stretch")

view = st.session_state.view

# ---------------------------------------------------------------- views
if view == "help":
    st.markdown("### People you can call")
    st.write("These services are free to call. You do not have to explain everything at once.")
    show_helplines()
    st.button(messages.BACK_TO_CHAT, key="back_from_help", on_click=back_to_chat)

elif view == "breathe":
    keys = list(breathing.ENABLED)
    chosen = st.radio("Exercise", keys, horizontal=True,
                      format_func=lambda k: breathing.EXERCISES[k].name,
                      index=keys.index(st.session_state.exercise_key))
    if chosen != st.session_state.exercise_key:
        st.session_state.exercise_key = chosen
        st.session_state.run_id += 1
    exercise = breathing.EXERCISES[st.session_state.exercise_key]
    st.markdown(f"### {exercise.name}")
    st.write(exercise.description)
    st.caption(messages.BREATHING_SAFETY_LINE)
    minutes = st.radio("How long?", breathing.DURATIONS_MINUTES, horizontal=True,
                       format_func=lambda m: f"{m} minute" + ("s" if m > 1 else ""),
                       index=breathing.DURATIONS_MINUTES.index(st.session_state.minutes))
    if minutes != st.session_state.minutes:
        st.session_state.minutes = minutes
        st.session_state.run_id += 1
    result = breathing_circle(exercise.as_data(minutes * 60), st.session_state.run_id, key="breathing")
    if result.finished:
        st.session_state.exercise_done = True
    if result.stopped:
        st.session_state.run_id += 1
        back_to_chat(after_exercise=False)
        st.rerun()
    st.button(messages.BACK_TO_CHAT, key="back_from_breathe", on_click=back_to_chat,
              kwargs={"after_exercise": bool(st.session_state.exercise_done)},
              type="primary" if st.session_state.exercise_done else "secondary")

else:
    prompt = st.chat_input("Type here", disabled=st.session_state.crisis_hold)
    if prompt:
        handle_input(prompt)
        if st.session_state.crisis_hold:
            st.rerun()          # draw the chat box again, now switched off
    last = len(st.session_state.messages) - 1
    for i, msg in enumerate(st.session_state.messages):
        show_message(msg, is_last=(i == last), index=i)
    if st.session_state.crisis_hold:
        st.button(messages.CRISIS_CONTINUE_BUTTON, key="btn_continue", on_click=release_crisis_hold)
