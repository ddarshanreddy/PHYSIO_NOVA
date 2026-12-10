"""End-to-end tests for temporal PKL smoothing, live framing adaptation, and GREEN/RED rep counting."""

from __future__ import annotations

from conftest import CHIN_FORWARD, CHIN_NEUTRAL, CHIN_RETRACTED, pose_frame

from inference.engine import AnalysisEngine
from inference.state import SessionStore
from schemas.responses import LandmarkInput, PostureStatus


def _inputs_from_coords(coords):
    frame = pose_frame(coords)
    return [
        LandmarkInput(
            name=lm.name,
            x=lm.x,
            y=lm.y,
            z=lm.z,
            visibility=lm.visibility,
        )
        for lm in frame.landmarks
    ]


def test_seated_hip_and_side_mirror_adaptation():
    """Seated user with hips below frame & only right side visible still gets evaluated."""
    coords = {
        "nose": (0.45, 0.20, 0.0, 0.95),
        "right_ear": (0.50, 0.21, 0.0, 0.95),
        "right_shoulder": (0.50, 0.50, 0.0, 0.95),
    }
    raw = pose_frame(coords)
    adapted = AnalysisEngine._adapt_live_pose_frame(raw)
    names = {lm.name for lm in adapted.landmarks}
    assert "left_ear" in names
    assert "left_shoulder" in names
    assert "left_hip" in names
    assert "right_hip" in names


def test_temporal_prediction_smoothing_prevents_flicker():
    store = SessionStore()
    state = store.get_or_create("sess-smooth", "chin_tucks")
    # Frame 1: single frame -> still detecting
    lbl1, _ = state.smooth_prediction("Neck Rotation", 0.65, min_votes=2)
    assert lbl1 == "Detecting Exercise..."
    # Frame 2: confirmed
    lbl2, _ = state.smooth_prediction("Neck Rotation", 0.70, min_votes=2)
    assert lbl2 == "Neck Rotation"
    # Frame 3: single noisy outlier should NOT immediately flip confirmed exercise
    lbl3, _ = state.smooth_prediction("Squat", 0.55, min_votes=2)
    assert lbl3 == "Neck Rotation"


def test_e2e_chin_tuck_correct_vs_incorrect_reps():
    engine = AnalysisEngine()
    sid = "e2e-chin-session"

    # 1. Valid cycle: NEUTRAL -> RETRACTED (held 3 frames) -> NEUTRAL (3 frames)
    r1 = engine.analyze_landmarks(
        _inputs_from_coords(CHIN_NEUTRAL), exercise_key="chin_tucks", session_id=sid, timestamp_ms=0
    )
    assert r1.postureStatus == PostureStatus.CORRECT

    for ts in (800, 1000, 1200):
        r2 = engine.analyze_landmarks(
            _inputs_from_coords(CHIN_RETRACTED), exercise_key="chin_tucks", session_id=sid, timestamp_ms=ts
        )
    assert r2.postureStatus == PostureStatus.CORRECT

    for ts in (2000, 2200, 2400):
        r3 = engine.analyze_landmarks(
            _inputs_from_coords(CHIN_NEUTRAL), exercise_key="chin_tucks", session_id=sid, timestamp_ms=ts
        )
    assert r3.repetitionCount == 1
    assert r3.incorrectRepetitionCount == 0

    # 2. Invalid posture (forward head) -> RED feedback, not counted as valid
    engine.analyze_landmarks(
        _inputs_from_coords(CHIN_NEUTRAL), exercise_key="chin_tucks", session_id=sid, timestamp_ms=3000
    )
    for ts in (3800, 4000, 4200):
        r_bad = engine.analyze_landmarks(
            _inputs_from_coords(CHIN_FORWARD), exercise_key="chin_tucks", session_id=sid, timestamp_ms=ts
        )
    assert r_bad.postureStatus == PostureStatus.INCORRECT
    assert len(r_bad.deviations) > 0
    assert r_bad.correctionMessage is not None
    assert r_bad.repetitionCount == 1

    # 3. Completed cycle with posture violation (retracted + chin lifted -> fails no_chin_lift)
    sid2 = "e2e-chin-bad-rep"
    bad_retract = dict(CHIN_RETRACTED)
    bad_retract["nose"] = (0.50, -0.30, 0.0, 0.95)  # sharp chin lift
    engine.analyze_landmarks(
        _inputs_from_coords(CHIN_NEUTRAL), exercise_key="chin_tucks", session_id=sid2, timestamp_ms=5000
    )
    for ts in (5800, 6000, 6200):
        r_lift = engine.analyze_landmarks(
            _inputs_from_coords(bad_retract), exercise_key="chin_tucks", session_id=sid2, timestamp_ms=ts
        )
    assert r_lift.postureStatus == PostureStatus.INCORRECT
    for ts in (7000, 7200, 7400, 7600):
        r_end = engine.analyze_landmarks(
            _inputs_from_coords(CHIN_NEUTRAL), exercise_key="chin_tucks", session_id=sid2, timestamp_ms=ts
        )
    assert r_end.repetitionCount == 0
    assert r_end.incorrectRepetitionCount == 1
    assert r_end.totalRepetitionCount == 1


def test_e2e_five_consecutive_repetitions_and_incomplete_rep():
    engine = AnalysisEngine()
    sid = "e2e-five-reps"
    t = 0

    # Incomplete rep: 170 -> 172 -> 170 (travel < 4.5 deg) must count 0
    for coords in (CHIN_NEUTRAL, CHIN_NEUTRAL):
        res = engine.analyze_landmarks(
            _inputs_from_coords(coords), exercise_key="chin_tucks", session_id=sid, timestamp_ms=t
        )
        t += 500
    assert res.repetitionCount == 0
    assert res.debugInfo is not None
    assert "allJointAngles" in res.debugInfo

    # 5 full valid repetitions
    for rep_idx in range(1, 6):
        for _ in range(3):
            res = engine.analyze_landmarks(
                _inputs_from_coords(CHIN_NEUTRAL), exercise_key="chin_tucks", session_id=sid, timestamp_ms=t
            )
            t += 300
        for _ in range(3):
            res = engine.analyze_landmarks(
                _inputs_from_coords(CHIN_RETRACTED), exercise_key="chin_tucks", session_id=sid, timestamp_ms=t
            )
            t += 300
        for _ in range(3):
            res = engine.analyze_landmarks(
                _inputs_from_coords(CHIN_NEUTRAL), exercise_key="chin_tucks", session_id=sid, timestamp_ms=t
            )
            t += 300
        assert res.repetitionCount == rep_idx
        assert res.incorrectRepetitionCount == 0

    assert res.repetitionCount == 5
    assert res.debugInfo["fsmState"] in ("COMPLETED", "REST")
