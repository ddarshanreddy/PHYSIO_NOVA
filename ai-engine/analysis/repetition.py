"""Module E — repetition counting.

A deterministic finite-state machine for physiotherapy repetition counting:

    REST -> ARMED (progress >= min_travel) -> COMPLETED / REJECTED (progress <= hysteresis)

While in REST (not armed), the anchor adapts to the user's resting extremum
in the opposite direction of movement so camera angle differences never trap
the state machine.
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
    initiated_at_ms: Optional[int] = None
    anchor: Optional[float] = None
    last_value: Optional[float] = None
    last_phase: Optional[str] = None
    rejected: int = 0
    samples: int = 0
    observed_range: Optional[float] = None
    _extreme: Optional[float] = None
    _had_posture_error: bool = False
    fsm_state: str = "IDLE"
    last_reason: str = "Waiting for starting position"
    rep_event_triggered: bool = False

    def reset(self) -> None:
        self.count = 0
        self.armed = False
        self.armed_at_ms = None
        self.initiated_at_ms = None
        self.anchor = None
        self.last_value = None
        self.last_phase = None
        self.rejected = 0
        self.samples = 0
        self.observed_range = None
        self._extreme = None
        self._had_posture_error = False
        self.fsm_state = "IDLE"
        self.last_reason = "Session reset"
        self.rep_event_triggered = False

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
    posture_valid: bool = True,
) -> RepetitionState:
    """Advance the finite-state machine with one observation."""
    state.samples += 1
    state.rep_event_triggered = False
    state.last_phase = phase or state.last_phase
    state.last_value = signal_value if signal_value is not None else state.last_value

    strategy = exercise.repetition
    if not strategy.counts_repetitions:
        state.fsm_state = "STATIC_EXERCISE"
        state.last_reason = "Static hold/stretch exercise (no rep counting)"
        return state

    if signal_value is None:
        state.last_reason = f"Required signal '{strategy.signal_key}' unavailable (landmark missing)"
        return state

    sign = _sign(strategy)
    rest = strategy.rest_value if strategy.rest_value is not None else signal_value

    if state.anchor is None:
        if strategy.rest_value is not None and abs(signal_value - rest) <= strategy.hysteresis:
            state.anchor = rest
        else:
            state.anchor = signal_value
        state._extreme = signal_value
        state.fsm_state = "REST"
        state.last_reason = "Starting position locked — begin movement"
        return state

    if not state.armed and posture_valid:
        # Adapt anchor to rest extremum only when posture is valid so slouching never drags the anchor
        if sign > 0 and signal_value < state.anchor:
            state.anchor = signal_value
        elif sign < 0 and signal_value > state.anchor:
            state.anchor = signal_value

    progress = (signal_value - state.anchor) * sign

    # Track farthest excursion from anchor in the counting direction
    if state._extreme is None:
        state._extreme = signal_value
    elif sign > 0:
        state._extreme = max(state._extreme, signal_value)
    else:
        state._extreme = min(state._extreme, signal_value)
    state.observed_range = abs(state._extreme - state.anchor)

    if not state.armed:
        if progress >= strategy.hysteresis and state.initiated_at_ms is None:
            state.initiated_at_ms = timestamp_ms
        elif progress < strategy.hysteresis * 0.5:
            state.initiated_at_ms = None

        if progress >= strategy.min_travel:
            state.armed = True
            state.armed_at_ms = timestamp_ms
            if state.initiated_at_ms is None:
                state.initiated_at_ms = timestamp_ms
            state._had_posture_error = not posture_valid
            state.fsm_state = "ARMED"
            state.last_reason = "Target range reached — return to start to complete rep"
        else:
            state.fsm_state = "REST"
            state.last_reason = (
                f"Movement range not completed ({progress:.1f}° / {strategy.min_travel:.1f}°)"
            )
        return state

    if not posture_valid:
        state._had_posture_error = True

    # Armed: waiting for return crossing within hysteresis
    if progress > strategy.hysteresis:
        state.fsm_state = "ARMED"
        state.last_reason = "Returning to starting position..."
        return state

    start_ms = state.initiated_at_ms if state.initiated_at_ms is not None else state.armed_at_ms
    if timestamp_ms is not None and start_ms is not None:
        duration_s = (timestamp_ms - start_ms) / 1000.0
        in_time = strategy.min_duration_s <= duration_s <= strategy.max_duration_s
    else:
        duration_s = 0.0
        in_time = True

    if in_time and not state._had_posture_error:
        state.count += 1
        state.rep_event_triggered = True
        state.fsm_state = "COMPLETED"
        state.last_reason = f"Valid repetition #{state.count} counted"
    else:
        state.rejected += 1
        state.fsm_state = "REJECTED"
        if state._had_posture_error:
            state.last_reason = "Posture condition failed during repetition"
        else:
            state.last_reason = (
                f"Repetition speed out of bounds ({duration_s:.2f}s, "
                f"expected {strategy.min_duration_s}-{strategy.max_duration_s}s)"
            )

    state.armed = False
    state.armed_at_ms = None
    state.initiated_at_ms = None
    state._had_posture_error = False
    state._extreme = signal_value
    state.anchor = (
        rest
        if strategy.rest_value is not None and abs(signal_value - rest) <= strategy.hysteresis
        else signal_value
    )
    return state
