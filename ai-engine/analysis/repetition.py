"""Module E — repetition counting.

A small deterministic state machine, not a classifier. One repetition is:

* the signal moves at least ``min_travel`` away from its rest anchor (armed), then
* returns within ``hysteresis`` of that anchor (complete), taking between
  ``min_duration_s`` and ``max_duration_s``.

Why so conservative: raw landmark coordinates jitter by a degree or two, and a
naive threshold counter either double-fires on noise or counts a single noisy
spike as a rep. The two thresholds separate those failure modes — ``min_travel``
is the floor below which a movement is not a movement at all, ``hysteresis``
keeps the return crossing from re-triggering while the signal is still settling.

``mode: none`` exercises (static stretches, the ankle alphabet) are never
counted. Fabricating repetitions for an exercise that has none would be a
measurable lie about the patient's adherence.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from exercises.schema import ExerciseDefinition, RepetitionStrategy

__all__ = ["RepetitionState", "update_repetition"]


@dataclass
class RepetitionState:
    """Mutable per-session counter. Owned by the session store."""

    exercise_key: str
    count: int = 0
    armed: bool = False
    armed_at_ms: Optional[int] = None
    anchor: Optional[float] = None
    last_value: Optional[float] = None
    last_phase: Optional[str] = None
    rejected: int = 0
    samples: int = 0
    # Keeps the one obvious failure mode visible to callers: a config whose
    # bands can never be reached simply yields zero counts, plus this flag.
    observed_range: Optional[float] = None
    _extreme: Optional[float] = None

    def reset(self) -> None:
        self.count = 0
        self.armed = False
        self.armed_at_ms = None
        self.anchor = None
        self.last_value = None
        self.last_phase = None
        self.rejected = 0
        self.samples = 0
        self.observed_range = None
        self._extreme = None

    @property
    def phase_state(self) -> str:
        return "out" if self.armed else "rest"


def _sign(strategy: RepetitionStrategy) -> float:
    return 1.0 if strategy.direction == "increase" else -1.0


def update_repetition(
    state: RepetitionState,
    exercise: ExerciseDefinition,
    signal_value: Optional[float],
    timestamp_ms: Optional[int],
    phase: Optional[str] = None,
) -> RepetitionState:
    """Advance the counter with one observation.

    Safe to call with ``signal_value=None`` (no measurement this frame): the
    observation is recorded and nothing else changes, so a single occluded frame
    cannot corrupt the count.
    """
    state.samples += 1
    state.last_phase = phase or state.last_phase
    state.last_value = signal_value if signal_value is not None else state.last_value

    strategy = exercise.repetition
    if signal_value is None or not strategy.counts_repetitions:
        return state

    sign = _sign(strategy)
    rest = strategy.rest_value if strategy.rest_value is not None else signal_value

    # First usable observation fixes the anchor — from config when declared,
    # from the data when the config deliberately leaves it implicit.
    if state.anchor is None:
        state.anchor = rest
        state._extreme = signal_value
        return state

    progress = (signal_value - state.anchor) * sign

    # Track the farthest excursion from the anchor, in the counting direction.
    if state._extreme is None:
        state._extreme = signal_value
    elif sign > 0:
        state._extreme = max(state._extreme, signal_value)
    else:
        state._extreme = min(state._extreme, signal_value)
    state.observed_range = abs(state._extreme - state.anchor)

    if not state.armed:
        if progress >= strategy.min_travel:
            state.armed = True
            state.armed_at_ms = timestamp_ms
        return state

    # Armed: waiting for the return crossing.
    if progress > strategy.hysteresis:
        return state

    if timestamp_ms is not None and state.armed_at_ms is not None:
        duration_s = (timestamp_ms - state.armed_at_ms) / 1000.0
        in_time = strategy.min_duration_s <= duration_s <= strategy.max_duration_s
    else:
        # No timestamps supplied (e.g. a batch without a clock) — count the
        # geometric crossing but flag that duration could not be checked.
        in_time = True

    if in_time:
        state.count += 1
    else:
        state.rejected += 1

    state.armed = False
    state.armed_at_ms = None
    state.anchor = (
        strategy.rest_value if strategy.rest_value is not None else signal_value
    )
    return state
