"""Phase detection and exercise recognition."""

import pytest

from analysis.recognition import RECOGNITION_WARNING, detect_phase, recognize
from features.angles import FeatureExtractor
from schemas.responses import PostureStatus

from conftest import CHIN_FORWARD, CHIN_NEUTRAL, CHIN_RETRACTED, pose_frame


def _features(definition, coords):
    frame = pose_frame(coords)
    return FeatureExtractor(
        min_visibility=definition.confidence.min_landmark_visibility
    ).extract(frame, definition.angles, definition.distances)


@pytest.mark.parametrize(
    "coords,expected",
    [
        (CHIN_NEUTRAL, "neutral"),
        (CHIN_RETRACTED, "retracted"),
        (CHIN_FORWARD, None),  # between/inside no band -> genuine transition
    ],
)
def test_phase_detection(chin_tucks, coords, expected):
    observation = detect_phase(chin_tucks, _features(chin_tucks, coords))
    assert observation.phase == expected
    if expected is None:
        assert observation.status == PostureStatus.UNCERTAIN
        assert observation.reason == "between_phase_bands"
    else:
        assert observation.status == PostureStatus.CORRECT
        assert observation.description


def test_unavailable_signal_is_uncertain_not_a_phase(chin_tucks):
    features = _features(chin_tucks, {})  # no landmarks at all
    observation = detect_phase(chin_tucks, features)
    assert observation.phase is None
    assert observation.status == PostureStatus.UNCERTAIN
    assert observation.reason == "phase_signal_unavailable"


def test_three_phase_exercise_resolves_each_band(catalog):
    """Ankle Alphabet declares three bands; each must select its own phase."""
    definition = catalog.get("ankle_alphabet")
    base = {
        "left_knee": (0.4, 0.2, 0.0, 0.95),
        "left_ankle": (0.5, 0.5, 0.0, 0.95),
    }
    cases = [
        ((0.6423, 0.4526, 0.0), "neutral"),        # 90.0 deg
        ((0.6089, 0.3968, 0.0), "dorsiflexed"),    # 65.0 deg
        ((0.6438, 0.5427, 0.0), "plantarflexed"),  # 125.0 deg
    ]
    for foot, expected in cases:
        coords = dict(base, left_foot_index=(*foot, 0.95))
        observation = detect_phase(definition, _features(definition, coords))
        assert observation.phase == expected


# --- recognition ---------------------------------------------------------------


def test_catalog_key_resolves(catalog):
    outcome = recognize(catalog, exercise_key="chin_tucks")
    assert outcome.recognized
    assert outcome.exercise.key == "chin_tucks"
    assert outcome.reason == "resolved"


def test_backend_uuid_does_not_resolve(catalog):
    """No id_map entry -> no claim. Guessing here would analyse the wrong exercise."""
    outcome = recognize(catalog, exercise_id="123e4567-e89b-12d3-a456-426614174000")
    assert not outcome.recognized
    assert outcome.exercise is None
    assert outcome.reason == "identifier_not_in_catalog"


def test_missing_identifier_is_distinguished(catalog):
    outcome = recognize(catalog)
    assert not outcome.recognized
    assert outcome.reason == "no_exercise_identifier_supplied"


def test_disabled_exercise_is_not_served(catalog):
    definition = catalog.get("chin_tucks")
    original = definition.enabled
    definition.enabled = False
    try:
        outcome = recognize(catalog, exercise_key="chin_tucks")
        assert not outcome.recognized
        assert outcome.reason == "exercise_disabled"
    finally:
        definition.enabled = original


def test_recognition_never_reports_motion_confidence(catalog):
    """No classifier is in use, so no confidence is invented anywhere."""
    outcome = recognize(catalog, exercise_key="chin_tucks")
    assert outcome.recognized
    assert outcome.__dataclass_fields__.keys() == {
        "exercise", "recognized", "exercise_id", "exercise_key", "reason"
    }
    assert "not reported" in RECOGNITION_WARNING
    assert "motion classification" in RECOGNITION_WARNING
