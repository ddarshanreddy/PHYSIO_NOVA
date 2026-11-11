"""Session store — bounded, expiring, and never mixing two exercises."""

import time

from inference.state import SessionStore


def test_creates_state_on_first_use():
    store = SessionStore(ttl_seconds=60)
    state = store.get_or_create("s1", "chin_tucks")
    assert state.exercise_key == "chin_tucks"
    assert state.repetition.count == 0
    assert store.get("s1") is state


def test_same_session_returns_same_counter():
    store = SessionStore(ttl_seconds=60)
    first = store.get_or_create("s1", "chin_tucks")
    first.repetition.count = 4
    second = store.get_or_create("s1", "chin_tucks")
    assert second.repetition.count == 4


def test_reused_session_for_a_different_exercise_starts_fresh():
    """Counting two exercises into one total would overstate adherence."""
    store = SessionStore(ttl_seconds=60)
    first = store.get_or_create("s1", "chin_tucks")
    first.repetition.count = 7
    second = store.get_or_create("s1", "wall_angels")
    assert second.exercise_key == "wall_angels"
    assert second.repetition.count == 0


def test_unknown_session_returns_none():
    assert SessionStore(ttl_seconds=60).get("nope") is None


def test_expired_sessions_are_evicted():
    store = SessionStore(ttl_seconds=0.0)
    store.get_or_create("s1", "chin_tucks")
    time.sleep(0.01)
    assert store.get("s1") is None
    assert len(store) == 0


def test_store_is_capped():
    """The engine has no auth of its own — unbounded sessions would be a
    trivial memory-exhaustion vector."""
    store = SessionStore(ttl_seconds=60, max_sessions=3)
    for index in range(10):
        store.get_or_create(f"s{index}", "chin_tucks")
    assert len(store) == 3


def test_smoothing_passes_first_value_then_blends():
    store = SessionStore(ttl_seconds=60)
    state = store.get_or_create("s1", "chin_tucks")
    assert state.smooth("cervical_alignment", 170.0, alpha=1.0) == 170.0
    assert state.smooth("cervical_alignment", 180.0, alpha=1.0) == 180.0
    blended = state.smooth("cervical_alignment", 180.0, alpha=0.5)
    assert blended == 180.0  # unchanged input stays put

    other = store.get_or_create("s2", "chin_tucks")
    first = other.smooth("cervical_alignment", 100.0, alpha=0.5)
    second = other.smooth("cervical_alignment", 200.0, alpha=0.5)
    assert first == 100.0
    assert second == 150.0


def test_drop_and_clear():
    store = SessionStore(ttl_seconds=60)
    store.get_or_create("s1", "chin_tucks")
    store.drop("s1")
    assert store.get("s1") is None
    store.get_or_create("s2", "chin_tucks")
    store.clear()
    assert len(store) == 0
