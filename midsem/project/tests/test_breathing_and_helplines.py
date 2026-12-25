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


@pytest.mark.parametrize("t,expected", [(0, "Breathe in"), (3.9, "Breathe in"), (4, "Hold"),
                                        (8, "Breathe out"), (12, "Hold"), (16, "Breathe in"),
                                        (35.5, "Breathe in"), (42, "Breathe out")])
def test_phase_at(t, expected):
    _, phase, _ = breathing.EXERCISES["box"].phase_at(t)
    assert phase.label == expected


def test_circle_grows_on_the_way_in_and_shrinks_on_the_way_out():
    box = breathing.EXERCISES["box"]
    assert box.phases[0].to_scale == breathing.MAX_SCALE
    assert box.phases[2].to_scale == breathing.MIN_SCALE


def test_component_data_is_plain_and_complete():
    data = breathing.EXERCISES["box"].as_data(120)
    assert data["total_seconds"] == 120
    json.dumps(data)                         # must be serialisable
    assert len(data["phases"]) == 4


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
