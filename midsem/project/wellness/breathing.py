"""Breathing exercises: the timings, kept apart from the screen so they can be tested."""
from __future__ import annotations

from dataclasses import dataclass

MIN_SCALE = 0.55      # the circle at the end of a breath out
MAX_SCALE = 1.0       # the circle at the end of a breath in
DURATIONS_MINUTES = (1, 2, 3)
DEFAULT_MINUTES = 2


@dataclass(frozen=True)
class Phase:
    label: str
    seconds: int
    to_scale: float


@dataclass(frozen=True)
class Exercise:
    key: str
    name: str
    description: str
    phases: tuple[Phase, ...]

    @property
    def cycle_seconds(self) -> int:
        return sum(p.seconds for p in self.phases)

    def cycles_in(self, total_seconds: int) -> int:
        """How many whole breaths fit in the given time."""
        return total_seconds // self.cycle_seconds

    def phase_at(self, t: float) -> tuple[int, Phase, float]:
        """The phase running `t` seconds after the start: (index, phase, seconds into it)."""
        t = t % self.cycle_seconds
        for i, phase in enumerate(self.phases):
            if t < phase.seconds:
                return i, phase, t
            t -= phase.seconds
        return len(self.phases) - 1, self.phases[-1], self.phases[-1].seconds

    def as_data(self, total_seconds: int) -> dict:
        """The plain data the on-screen component needs."""
        return {
            "key": self.key,
            "name": self.name,
            "total_seconds": total_seconds,
            "min_scale": MIN_SCALE,
            "phases": [{"label": p.label, "seconds": p.seconds, "to_scale": p.to_scale}
                       for p in self.phases],
        }


EXERCISES: dict[str, Exercise] = {
    "box": Exercise(
        key="box",
        name="Box breathing",
        description="Breathe in, hold, breathe out, hold, each for four seconds.",
        phases=(Phase("Breathe in", 4, MAX_SCALE), Phase("Hold", 4, MAX_SCALE),
                Phase("Breathe out", 4, MIN_SCALE), Phase("Hold", 4, MIN_SCALE)),
    ),
}

ENABLED = ("box",)


def available() -> list[Exercise]:
    return [EXERCISES[k] for k in ENABLED]
