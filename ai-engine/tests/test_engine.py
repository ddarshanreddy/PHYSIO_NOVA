"""End-to-end engine tests: landmarks in, AnalysisResult out."""

import base64

import numpy as np
import pytest

from inference.engine import AnalysisEngine, EngineError
from pose.landmarker import encode_frame
from schemas.responses import PostureStatus

from conftest import CHIN_FORWARD, CHIN_NEUTRAL, CHIN_RETRACTED, pose_frame

BACKEND_UUID = "7f9d2c4e-1a2b-4c3d-8e5f-0a1b2c3d4e5f"


def _landmarks(coords):
    return [
        {"name": name, "x": v[0], "y": v[1], "z": v[2], "visibility": v[3]}
        for name, v in coords.items()
    ]


def _as_inputs(coords):
    from schemas.responses import LandmarkInput

    return [LandmarkInput(**item) for item in _landmarks(coords)]


# --- happy path ----------------------------------------------------------------


def test_correct_posture_is_reported(engine):
    result = engine.analyze_landmarks(
        _as_inputs(CHIN_NEUTRAL), exercise_key="chin_tucks"
    )
    assert result.exerciseRecognized is True
    assert result.exerciseKey == "chin_tucks"
    assert result.detectedExercise == "Chin Tucks"
    assert result.postureStatus == PostureStatus.CORRECT
    assert result.movementPhase.phase == "neutral"
    assert result.overallAccuracy == pytest.approx(100.0)
    assert result.overallConfidence is not None
    assert result.feedback and "Good chin tuck" in result.feedback[0]
    assert result.correctionMessage is None
    assert result.deviations == []


def test_joint_angles_carry_targets_and_optimality(engine):
    result = engine.analyze_landmarks(
        _as_inputs(CHIN_NEUTRAL), exercise_key="chin_tucks"
    )
    keys = {angle.angleKey for angle in result.jointAngles}
    assert keys == {"cervical_alignment", "head_pitch"}
    cervical = next(a for a in result.jointAngles if a.angleKey == "cervical_alignment")
    assert cervical.currentAngle == pytest.approx(170.0, abs=0.5)
    assert cervical.targetAngleMin == 160.0
    assert cervical.targetAngleMax == 176.0
    assert cervical.isOptimal is True
    assert cervical.confidence == pytest.approx(0.95)


def test_incorrect_posture_is_reported_with_a_correction(engine):
    result = engine.analyze_landmarks(
        _as_inputs(CHIN_FORWARD), exercise_key="chin_tucks"
    )
    assert result.postureStatus == PostureStatus.INCORRECT
    assert result.correctionMessage
    assert result.feedback
    assert [d.ruleId for d in result.deviations] == ["forward_head_posture"]
    assert result.overallAccuracy == pytest.approx(75.0)


def test_result_never_claims_validated_thresholds(engine):
    result = engine.analyze_landmarks(
        _as_inputs(CHIN_NEUTRAL), exercise_key="chin_tucks"
    )
    assert result.thresholdsValidated is False
    assert any("placeholder" in warning for warning in result.warnings)


def test_no_recognition_confidence_is_invented(engine):
    result = engine.analyze_landmarks(
        _as_inputs(CHIN_NEUTRAL), exercise_key="chin_tucks"
    )
    assert result.recognitionConfidence is None
    assert any("identity-based" in warning for warning in result.warnings)


# --- honest failure modes ------------------------------------------------------


def test_unresolved_backend_uuid_yields_uncertain_not_a_guess(engine):
    """The id_map ships empty, so a backend UUID cannot be mapped yet."""
    result = engine.analyze_landmarks(
        _as_inputs(CHIN_NEUTRAL), exercise_id=BACKEND_UUID
    )
    assert result.exerciseRecognized is False
    assert result.postureStatus == PostureStatus.UNCERTAIN
    assert result.overallAccuracy is None
    assert result.jointAngles == []
    assert any(w.startswith("exercise_unresolved") for w in result.warnings)


def test_no_pose_detected_reports_the_camera_problem(engine):
    result = engine.analyze_landmarks(
        _as_inputs(CHIN_NEUTRAL), exercise_key="chin_tucks", frame_index=0
    )
    assert result.postureStatus == PostureStatus.CORRECT

    empty = engine.analyze_pose_frames([pose_frame({}, detected=False)],
                                       exercise_key="chin_tucks")
    assert empty.postureStatus == PostureStatus.UNCERTAIN
    assert empty.feedback == [engine.registry.get("chin_tucks").feedback.no_pose]
    assert any("No person detected" in w for w in empty.warnings)
    assert empty.overallAccuracy is None


def test_low_landmark_confidence_downgrades_incorrect_to_uncertain(engine):
    """Weak evidence must never produce a confident 'you are doing it wrong'."""
    coords = {name: (v[0], v[1], v[2], 0.4) for name, v in CHIN_FORWARD.items()}
    result = engine.analyze_landmarks(_as_inputs(coords), exercise_key="chin_tucks")
    assert result.postureStatus == PostureStatus.UNCERTAIN
    assert any("below the configured floor" in w for w in result.warnings)
    assert result.overallConfidence == pytest.approx(0.4)


def test_partial_batch_is_reported_not_ignored(engine):
    frames = [pose_frame(CHIN_NEUTRAL, frame_index=0),
              pose_frame({}, frame_index=1, detected=False)]
    result = engine.analyze_pose_frames(frames, exercise_key="chin_tucks")
    assert result.postureStatus == PostureStatus.CORRECT
    assert any("1 of 2" in w for w in result.warnings)


def test_too_many_frames_is_rejected(engine):
    frames = [b"\x00" * 4 for _ in range(engine.settings.MAX_FRAMES_PER_REQUEST + 1)]
    with pytest.raises(EngineError):
        engine.analyze_encoded(frames, exercise_key="chin_tucks")


def test_empty_batch_is_rejected(engine):
    with pytest.raises(EngineError):
        engine.analyze_encoded([], exercise_key="chin_tucks")


def test_undecodable_frame_raises_instead_of_guessing(engine):
    with pytest.raises(ValueError):
        engine.analyze_encoded([b"not an image"], exercise_key="chin_tucks")


# --- statefulness --------------------------------------------------------------


def test_repetitions_accumulate_across_requests(direct_engine):
    """The backend sends one frame per request; the counter must persist."""
    session = "11111111-1111-1111-1111-111111111111"
    sequence = [
        (CHIN_NEUTRAL, 0),
        (CHIN_RETRACTED, 1000),
        (CHIN_NEUTRAL, 2500),
    ]
    counts = []
    for coords, ts in sequence:
        result = direct_engine.analyze_landmarks(
            _as_inputs(coords),
            exercise_key="chin_tucks",
            session_id=session,
            timestamp_ms=ts,
        )
        counts.append(result.repetitionCount)
    assert counts == [0, 0, 1]


def test_sessions_do_not_share_counters(direct_engine):
    first, second = "aaaaaaa1-0000-0000-0000-000000000000", "aaaaaaa2-0000-0000-0000-000000000000"
    for coords, ts in [(CHIN_NEUTRAL, 0), (CHIN_RETRACTED, 1000), (CHIN_NEUTRAL, 2500)]:
        direct_engine.analyze_landmarks(
            _as_inputs(coords), exercise_key="chin_tucks", session_id=first, timestamp_ms=ts
        )
    other = direct_engine.analyze_landmarks(
        _as_inputs(CHIN_NEUTRAL), exercise_key="chin_tucks", session_id=second, timestamp_ms=9999
    )
    assert other.repetitionCount == 0


def test_state_is_dropped_when_not_requested(engine):
    result = engine.analyze_landmarks(
        _as_inputs(CHIN_NEUTRAL), exercise_key="chin_tucks", maintain_state=False
    )
    assert result.sessionId is None
    assert result.repetitionCount == 0


# --- provenance ----------------------------------------------------------------


def test_backend_payload_shape(engine):
    """backend/app/api/v1/ai.py stores this dict verbatim in ai_analysis_records."""
    payload = engine.analyze_landmarks(
        _as_inputs(CHIN_NEUTRAL), exercise_key="chin_tucks"
    ).to_backend_payload()
    for required in ("jointAngles", "overallAccuracy", "feedback", "postureStatus",
                     "movementPhase", "repetitionCount", "thresholdsValidated",
                     "modelVersion", "landmarks"):
        assert required in payload
    assert isinstance(payload["jointAngles"], list)
    assert isinstance(payload["feedback"], list)


def test_model_version_comes_from_settings(engine, engine_settings):
    result = engine.analyze_landmarks(
        _as_inputs(CHIN_NEUTRAL), exercise_key="chin_tucks"
    )
    assert result.modelVersion == engine_settings.MODEL_VERSION
    assert result.processingLatencyMs >= 0.0


# --- real pose backend ---------------------------------------------------------


def test_unresolved_exercise_with_a_real_frame_still_yields_uncertain(engine):
    """A real image + an id the engine cannot map: honest UNCERTAIN, HTTP 200."""
    image = np.zeros((480, 640, 3), dtype=np.uint8)
    result = engine.analyze_encoded(
        [encode_frame(image, ".jpg")],
        exercise_id=BACKEND_UUID,
        session_id="22222222-2222-2222-2222-222222222222",
    )
    assert result.postureStatus == PostureStatus.UNCERTAIN
    assert result.exerciseRecognized is False
    assert any(w.startswith("exercise_unresolved") for w in result.warnings)


def test_blank_frame_against_a_known_exercise_reports_no_pose(engine):
    image = np.zeros((480, 640, 3), dtype=np.uint8)
    result = engine.analyze_encoded(
        [encode_frame(image, ".jpg")], exercise_key="chin_tucks"
    )
    assert result.exerciseRecognized is True
    assert result.postureStatus == PostureStatus.UNCERTAIN
    assert any("No person detected" in w for w in result.warnings)
    assert result.overallAccuracy is None
