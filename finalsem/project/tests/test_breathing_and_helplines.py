import json

import pytest

from wellness import breathing
from wellness.helplines import DEFAULT_PATH, load_helplines


def test_box_breathing_timing():
    box = breathing.EXERCISES["box"]
    assert [p.seconds for p in box.phases] == [4, 4, 4, 4]
    assert [p.label for p in box.phases] == ["Breathe in", "Hold", "Breathe out", "Hold"]
    assert box.cycle_seconds == 16
    assert box.cycles_in(120) == 7


def test_478_timing():
    ex = breathing.EXERCISES["478"]
    assert [p.seconds for p in ex.phases] == [4, 7, 8]
    assert [p.label for p in ex.phases] == ["Breathe in", "Hold", "Breathe out"]
    assert ex.cycle_seconds == 19
    assert ex.cycles_in(120) == 6


def test_slow_paced_timing_is_about_six_breaths_a_minute():
    ex = breathing.EXERCISES["slow"]
    assert [p.seconds for p in ex.phases] == [5, 5]
    assert 60 / ex.cycle_seconds == 6


def test_three_exercises_are_offered_in_order():
    assert breathing.ENABLED == ("box", "478", "slow")
    assert [e.name for e in breathing.available()] == ["Box breathing", "4-7-8 breathing", "Slow paced breathing"]


@pytest.mark.parametrize("key,t,expected", [
    ("box", 0, "Breathe in"), ("box", 3.9, "Breathe in"), ("box", 4, "Hold"), ("box", 8, "Breathe out"),
    ("box", 12, "Hold"), ("box", 16, "Breathe in"), ("box", 35.5, "Breathe in"), ("box", 42, "Breathe out"),
    ("478", 3.9, "Breathe in"), ("478", 4, "Hold"), ("478", 11, "Breathe out"), ("478", 19, "Breathe in"),
    ("slow", 4.9, "Breathe in"), ("slow", 5, "Breathe out"), ("slow", 10, "Breathe in"),
])
def test_phase_at(key, t, expected):
    _, phase, _ = breathing.EXERCISES[key].phase_at(t)
    assert phase.label == expected


@pytest.mark.parametrize("key", ["box", "478", "slow"])
def test_circle_grows_on_the_way_in_and_shrinks_on_the_way_out(key):
    phases = breathing.EXERCISES[key].phases
    assert phases[0].to_scale == breathing.MAX_SCALE
    assert [p for p in phases if p.label == "Breathe out"][0].to_scale == breathing.MIN_SCALE


@pytest.mark.parametrize("key", ["box", "478", "slow"])
def test_component_data_is_plain_and_complete(key):
    data = breathing.EXERCISES[key].as_data(120)
    assert data["total_seconds"] == 120
    json.dumps(data)                         # must be serialisable
    assert len(data["phases"]) == len(breathing.EXERCISES[key].phases)


def test_durations_offered():
    assert breathing.DURATIONS_MINUTES == (1, 2, 3)
    assert breathing.DEFAULT_MINUTES in breathing.DURATIONS_MINUTES


def test_helpline_file_is_valid_and_has_the_numbers_we_rely_on():
    services, checked = load_helplines()
    numbers = {s.number for s in services}
    assert {"14416", "112"} <= numbers
    assert checked
    for s in services:
        assert s.tel and s.hours and s.name


def test_kiran_is_not_listed():
    raw = DEFAULT_PATH.read_text(encoding="utf-8")
    assert "KIRAN" not in raw and "1800-599-0019" not in raw
