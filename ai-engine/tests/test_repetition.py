"""Repetition counting — conservative by design."""

import pytest

from analysis.repetition import RepetitionState, update_repetition


def _stream(definition, samples, start_ms=0, step_ms=1000):
    state = RepetitionState(exercise_key=definition.key)
    for index, value in enumerate(samples):
        update_repetition(state, definition, value, start_ms + index * step_ms)
    return state


def test_one_full_oscillation_counts_one(chin_tucks):
    state = _stream(chin_tucks, [170.0, 179.0, 170.0])
    assert state.count == 1
    assert state.rejected == 0


def test_two_oscillations_count_two(chin_tucks):
    state = _stream(chin_tucks, [170.0, 179.0, 170.0, 179.0, 170.0])
    assert state.count == 2


def test_insufficient_travel_counts_nothing(chin_tucks):
    # 170 -> 173 is only 3 degrees of a required 6: not a repetition.
    state = _stream(chin_tucks, [170.0, 173.0, 170.0])
    assert state.count == 0
    assert state.armed is False


def test_too_fast_return_is_rejected_not_counted(chin_tucks):
    # 0.5 s round trip is under min_duration_s (0.8) — landmark noise, not a rep.
    state = _stream(chin_tucks, [170.0, 179.0, 170.0], step_ms=500)
    assert state.count == 0
    assert state.rejected == 1


def test_return_within_hysteresis_completes_the_count(chin_tucks):
    # 172 is within 3 degrees of the 170 anchor -> the cycle is closed.
    state = RepetitionState(exercise_key="chin_tucks")
    for value, ts in [(170.0, 0), (179.0, 1000), (172.0, 2500)]:
        update_repetition(state, chin_tucks, value, ts)
    assert state.count == 1


def test_signal_that_never_returns_never_counts(chin_tucks):
    state = _stream(chin_tucks, [170.0, 179.0, 179.5, 179.0])
    assert state.count == 0
    assert state.armed is True


def test_missing_measurement_does_not_corrupt_the_count(chin_tucks):
    state = RepetitionState(exercise_key="chin_tucks")
    for value, ts in [(170.0, 0), (179.0, 1000), (None, 1500), (170.0, 2500)]:
        update_repetition(state, chin_tucks, value, ts)
    assert state.count == 1
    assert state.samples == 4


def test_decrease_direction_counts_like_increase(catalog):
    definition = catalog.get("side_leg_raises")  # rest 90 -> peak 62
    state = RepetitionState(exercise_key=definition.key)
    for value, ts in [(90.0, 0), (70.0, 1000), (90.0, 2500)]:
        update_repetition(state, definition, value, ts)
    assert state.count == 1


def test_exercise_without_counting_never_counts(catalog):
    definition = catalog.get("wrist_extensor_stretch")  # static stretch
    state = RepetitionState(exercise_key=definition.key)
    for value, ts in [(175.0, 0), (130.0, 1000), (175.0, 2500)]:
        update_repetition(state, definition, value, ts)
    assert state.count == 0
    assert state.samples == 3  # observations are still recorded


def test_reset_returns_to_clean_state(chin_tucks):
    state = _stream(chin_tucks, [170.0, 179.0, 170.0])
    assert state.count == 1
    state.reset()
    assert state.count == 0
    assert state.anchor is None
    assert state.samples == 0


def test_observed_range_exposes_unreachable_configs(chin_tucks):
    """A config whose band is too wide should say so instead of silently
    reporting zero reps forever."""
    state = _stream(chin_tucks, [170.0, 171.0, 170.5, 170.0])
    assert state.count == 0
    assert state.observed_range is not None
    assert state.observed_range < chin_tucks.repetition.min_travel


def test_without_timestamps_rep_is_still_counted(chin_tucks):
    state = RepetitionState(exercise_key="chin_tucks")
    for value in (170.0, 179.0, 170.0):
        update_repetition(state, chin_tucks, value, None)
    assert state.count == 1
