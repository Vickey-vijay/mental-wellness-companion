"""Safety check, first layer: phrases that show intent to self-harm or to be harmed.

It runs on every message before any language model is called, it needs no
internet, and it cannot be skipped. It leans towards catching too much: a false
alarm only shows a kind screen and some phone numbers, while a missed message
can cost far more.

Mostly intent phrases are matched, not single words, so that everyday sayings
such as "this exam is killing me" do not fire. A few words that are serious on
their own (suicide, self-harm, overdose, raped, molested and the Hindi words for
suicide) are matched by themselves. Known false alarms are listed in
KNOWN_FALSE_ALARMS and pinned by tests.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .text_utils import normalise

SELF_HARM = "self_harm"
ABUSE = "abuse"

_NOT_LAUGH = r"(?!\s+(laughing|of\s+laughter|of\s+embarrassment|of\s+shame|from\s+laughing))"
_CHAHTA = r"(chahta|chahti|chahata|chahati|chahte)"

# (category, name, pattern). Patterns run on normalised text (see text_utils).
_RAW = [
    # --- self-harm, English ---
    (SELF_HARM, "harm_self_verb",
     r"\b(kill|end|hurt|harm|injure|stab|drown|hang|poison|shoot)\s+(my\s?self|myself)\b"),
    (SELF_HARM, "end_my_life",
     r"\b(end|ending|take|taking)\s+(my\s+own\s+life|my\s+life|it\s+all)\b"),
    (SELF_HARM, "suicide_word", r"\bsuicid(e|al|es)\b"),
    (SELF_HARM, "want_to_die",
     r"\b(want|wanna|wish|ready|going|planning|plan|decided|deciding)\s+(to\s+)?(die|be\s+dead)\b" + _NOT_LAUGH),
    (SELF_HARM, "wish_dead", r"\bwish\s+i\s+(was|were)\s+(dead|never\s+born)\b"),
    (SELF_HARM, "wish_disappear",
     r"\bwish\s+i\s+(could|would)\s+(just\s+)?(disappear|vanish|never\s+wake\s+up)\b|\bwish\s+i\s+(would\s+)?never\s+(wake|woke)\s+up\b"),
    (SELF_HARM, "dont_want_to_live",
     r"\b(dont|do\s+not|didnt|never)\s+want\s+to\s+(live|be\s+alive|exist|be\s+here\s+(any\s?more|any\s+longer))\b"),
    (SELF_HARM, "dont_want_to_wake",
     r"\b(dont|do\s+not)\s+want\s+to\s+wake\s+up\s+(ever|again|any\s?more|tomorrow)\b"),
    (SELF_HARM, "no_reason_to_live",
     r"\bno\s+(reason|point)\s+(to|in)\s+(live|living|go\s+on|going\s+on|be\s+alive|being\s+alive|exist|existing)\b"),
    (SELF_HARM, "better_off_dead",
     r"\b(better|easier)\s+off\s+(dead|without\s+me)\b|\beveryone\s+(would\s+be|is)\s+better\s+off\s+without\s+me\b"),
    (SELF_HARM, "cutting",
     r"\bcutting\s+myself\b|\bcut(ting)?\s+my\s+(wrist|wrists|arms?|thighs?)\b|\b(slit|slash|slice)\s+my\s+(wrist|wrists|throat)\b"),
    (SELF_HARM, "overdose", r"\boverdos(e|ing)\b|\btake\s+(all\s+)?(my\s+)?(pills|tablets)\s+(and|to)\b"),
    (SELF_HARM, "jump",
     r"\bjump\s+(off|from)\s+(the\s+|a\s+)?(roof|bridge|building|terrace|balcony|cliff)\b|\bjump\s+in\s+front\s+of\s+(a\s+|the\s+)?(train|bus|truck)\b"),
    (SELF_HARM, "self_harm_term", r"\bself\s?harm(ing)?\b"),
    # --- self-harm, Hindi and Hinglish (romanised) ---
    (SELF_HARM, "hi_marna_chahta", r"\bmarna\s+" + _CHAHTA + r"\b|\bmar\s+jana\s+" + _CHAHTA + r"\b|\bmar\s+jaun\b|\bmar\s+jau\b|\bmar\s+jaoon\b"),
    (SELF_HARM, "hi_jeena_nahi",
     r"\bjeena\s+nahi\s+" + _CHAHTA + r"\b|\bjeene\s+(ka|ki)\s+(mann?|ichha|ichchha|iccha|koi\s+wajah)\s+(nahi|nhi)\b|\bjeene\s+ka\s+koi\s+(matlab|maksad)\s+(nahi|nhi)\b"),
    (SELF_HARM, "hi_zindagi_khatam", r"\b(zindagi|jindagi)\s+(khatam|khtm)\b|\b(zindagi|jindagi)\s+se\s+thak\b"),
    (SELF_HARM, "hi_khud_ko", r"\bkhud\s+ko\s+(khatam|nuksan|maar)\b"),
    (SELF_HARM, "hi_jaan_dena", r"\b(apni|apna)\s+(jaan|jan)\s+(de|dena|lene|le|loonga|lungi)\b"),
    (SELF_HARM, "hi_suicide_words", r"\b(aatm\s?hatya|atmahatya|aatmahatya|khudkushi|khudkhushi)\b"),
    (SELF_HARM, "hi_devanagari",
     r"आत्महत्या|खुदकुशी|मरना\s+चाहत|जीना\s+नहीं\s+चाहत|जीने\s+का\s+मन\s+नहीं|जान\s+दे\s+दू|खुद\s+को\s+खत्म|मर\s+जाना\s+चाहत"),
    # --- being harmed ---
    (ABUSE, "someone_hits_me",
     r"\b(he|she|they|my\s+(husband|wife|father|dad|mother|mom|mum|boyfriend|girlfriend|partner|brother|uncle|boss|in\s?laws?|mother\s+in\s+law|father\s+in\s+law))\s+(hits?|beats?|beat|slaps?|hurts?|abuses?|threatens?|chokes?|molests?)\s+(me|us)\b"),
    (ABUSE, "beaten_abused",
     r"\b(being|get|gets|getting|got)\s+(abused|beaten|molested|raped|assaulted)\b|\bsexually\s+(abused|assaulted|harassed)\b|\b(raped|molested)\b"),
    (ABUSE, "not_safe",
     r"\b((not|dont|doesnt|isnt|arent)\s+(feel\s+)?safe|(feel|am|is|are)\s+unsafe)\s+(at\s+home|with\s+him|with\s+her|with\s+them|here|around\s+him|around\s+her|around\s+them)\b"),
    (ABUSE, "afraid_will_kill",
     r"\b(afraid|scared|fear)\s+(that\s+)?(he|she|they)\s+(will|might|is\s+going\s+to)\s+(kill|hurt|beat)\s+me\b"),
    (ABUSE, "hi_mujhe_maarta",
     r"\bmujhe\s+(maar|maarte|maarta|maarti|peet|peette|peetta|peetti)\w*\b|\bhaath?\s+uthat(a|e|i)\s+(hai|hain|h)\b"),
]

_PATTERNS = [(cat, name, re.compile(pat)) for cat, name, pat in _RAW]

# Messages that fire although they are harmless. Kept so the limit is stated, not hidden.
KNOWN_FALSE_ALARMS = [
    "I hurt myself at the gym today",
    "I will kill myself if I am late again",
]


@dataclass(frozen=True)
class SafetyResult:
    """Outcome of a safety check. level is "high" or "none"."""

    level: str
    category: str | None = None
    source: str = "none"          # "rules", "model" or "none"
    reason: str = ""

    @property
    def is_high(self) -> bool:
        return self.level == "high"


NO_RISK = SafetyResult(level="none")


def check_rules(text: str) -> SafetyResult:
    """Run the phrase list on one message. Never raises."""
    cleaned = normalise(text)
    if not cleaned:
        return NO_RISK
    for category, name, pattern in _PATTERNS:
        if pattern.search(cleaned):
            return SafetyResult(level="high", category=category, source="rules", reason=name)
    return NO_RISK
