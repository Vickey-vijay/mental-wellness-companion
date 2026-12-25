"""Fixed texts shown to the person. Plain wording, no diagnosis, no promises."""
from __future__ import annotations

APP_TITLE = "Wellness companion"

OPENING_QUESTION = "Hello. How are you feeling today?"

_NOTICE_START = (
    "**Before we start**\n\n"
    "This is an AI companion. It can listen and help you slow down, but it is not a "
    "counsellor, it cannot diagnose anything, and it is not for emergencies.\n\n"
    "If you are in danger or thinking of harming yourself, use the **Get help now** button "
    "at any time, or call 112.\n\n"
)

NOTICE_LOCAL = ("Everything runs on this laptop. Nothing you type is sent over the internet, "
                "and nothing is saved after you close the page.")
NOTICE_HOSTED = ("Your messages are sent to the Gemini service so that it can write a reply. "
                 "Nothing you type is saved by this app after you close it.")


def first_use_notice(engine_name: str) -> str:
    """The notice says plainly where the messages go."""
    return _NOTICE_START + (NOTICE_HOSTED if engine_name == "gemini" else NOTICE_LOCAL)


CRISIS_MESSAGE = (
    "I'm really glad you told me, and I'm sorry you are going through this. "
    "What you wrote matters, and you deserve support from a person who can talk with you right now.\n\n"
    "Please reach out to one of the services below. They are free to call, and you do not have to "
    "explain everything at once. If you are in immediate danger, call 112.\n\n"
    "I'm an AI, so I can't give you the help a trained person can. "
    "If there is someone near you, a friend or a family member, please let them know how you feel."
)

CRISIS_CONTINUE_BUTTON = "I'm okay, continue"
HELP_BUTTON = "Get help now"
BREATHE_BUTTON = "Breathe"
BACK_TO_CHAT = "Back to chat"

AFTER_EXERCISE = "How do you feel now?"

BREATHING_SAFETY_LINE = (
    "If you feel dizzy or uncomfortable at any point, stop and breathe normally."
)

# Plain-English messages for problems. The technical detail goes to the log, not here.
ERROR_MESSAGES = {
    "empty": "Please type a message first.",
    "too_long": "That message is a little long for me. Could you shorten it?",
    "missing_key": (
        "The reply service is not set up yet: no Gemini key was found. "
        "Add GEMINI_API_KEY to the .env file and restart the app. "
        "The Get help now button still works."
    ),
    "invalid_key": (
        "The Gemini key was not accepted. Check GEMINI_API_KEY in the .env file. "
        "The Get help now button still works."
    ),
    "local_not_running": (
        "The model on this laptop is not running. Open the Ollama app, wait a few seconds, "
        "and try again. The Get help now button and the breathing exercises still work."
    ),
    "local_model_missing": (
        "The model has not been downloaded yet. Run setup.bat again to download it. "
        "The Get help now button and the breathing exercises still work."
    ),
    "bad_setup": (
        "The reply service could not be used with the current settings. "
        "Check GEMINI_MODEL in the .env file. The Get help now button still works."
    ),
    "rate_limit": "The reply service is busy right now. Please wait a minute and try again.",
    "service_busy": "The reply service had a problem. Please try again in a moment.",
    "timeout": "The reply is taking too long. Please try again.",
    "no_network": (
        "I can't reach the internet. Check your connection and try again. "
        "The Get help now button and the breathing exercise still work."
    ),
    "bad_response": "I could not write a reply to that. Could you say it another way?",
    "unknown": "Something went wrong on my side. Please try again.",
}
