"""Posture rule evaluation — the three-valued semantics are the contract."""

import pytest

from analysis.posture import (
    aggregate_status,
    build_feedback,
    evaluate_rules,
    overall_accuracy,
)
from features.angles import FeatureExtractor
from schemas.landmarks import PoseFrame
from schemas.responses import PostureStatus

from conftest import CHIN_FORWARD, CHIN_NEUTRAL, pose_frame


def _evaluate(definition, coords, frame_index=0, detected=True):
    frame = pose_frame(coords, frame_index=frame_index, detected=detected)
    extractor = FeatureExtractor(
        min_visibility=definition.confidence.min_landmark_visibility
    )
    features = extractor.extract(frame, definition.angles, definition.distances)

    from analysis.recognition import detect_phase

    phase = detect_phase(definition, features)
    outcomes = evaluate_rules(definition, phase.phase, frame, features)
    return frame, features, phase, outcomes


def test_correct_posture_passes_every_applicable_rule(chin_tucks):
    _, _, phase, outcomes = _evaluate(chin_tucks, CHIN_NEUTRAL)
    assert phase.phase == "neutral"
    assert outcomes
    assert aggregate_status(outcomes) == PostureStatus.CORRECT
    assert overall_accuracy(outcomes) == pytest.approx(100.0)


def test_forward_head_is_incorrect_not_uncertain(chin_tucks):
    _, _, phase, outcomes = _evaluate(chin_tucks, CHIN_FORWARD)
    # 150 deg falls in no declared band, so phase-specific rules are skipped
    # rather than failing: the movement simply is not where they apply.
    assert phase.phase is None
    failures = [o for o in outcomes if o.status == PostureStatus.INCORRECT]
    assert [o.rule_id for o in failures] == ["forward_head_posture"]
    assert aggregate_status(outcomes) == PostureStatus.INCORRECT
    # Decidable rules still produce a score: 3 of 4 passed.
    assert overall_accuracy(outcomes) == pytest.approx(75.0)


def test_missing_landmark_yields_uncertain_never_incorrect(chin_tucks):
    truncated = {k: v for k, v in CHIN_NEUTRAL.items() if k != "left_shoulder"}
    _, _, _, outcomes = _evaluate(chin_tucks, truncated)
    assert outcomes
    assert all(o.status == PostureStatus.UNCERTAIN for o in outcomes)
    assert aggregate_status(outcomes) == PostureStatus.UNCERTAIN
    # Nothing was decidable -> no score at all, rather than a damning 0 %.
    assert overall_accuracy(outcomes) is None


def test_unobservable_rule_is_always_uncertain(catalog):
    definition = catalog.get("towel_stretch")
    coords = {
        "left_hip": (0.4, 0.3, 0.0, 0.95),
        "left_knee": (0.55, 0.3, 0.0, 0.95),
        "left_ankle": (0.55, 0.7, 0.0, 0.95),
        "left_foot_index": (0.7, 0.7, 0.0, 0.95),
    }
    _, _, _, outcomes = _evaluate(definition, coords)
    unobservable = [o for o in outcomes if o.reason == "criterion_not_observable_by_pose_estimation"]
    assert len(unobservable) == 1
    assert unobservable[0].status == PostureStatus.UNCERTAIN
    assert aggregate_status(outcomes) == PostureStatus.UNCERTAIN


def test_phase_specific_rule_is_skipped_outside_its_phase(chin_tucks):
    _, _, phase, outcomes = _evaluate(chin_tucks, CHIN_NEUTRAL)
    assert phase.phase == "neutral"
    rule_ids = {o.rule_id for o in outcomes}
    # Declared for phase=retracted only.
    assert "retraction_achieved" not in rule_ids
    assert "forward_head_posture" in rule_ids


def test_any_incorrect_outranks_uncertain():
    from analysis.posture import RuleOutcome
    from schemas.responses import Severity

    uncertain = RuleOutcome(
        rule_id="a", description="", joint="x", status=PostureStatus.UNCERTAIN,
        severity=Severity.LOW, deviation_message="", correction_message="",
    )
    incorrect = RuleOutcome(
        rule_id="b", description="", joint="x", status=PostureStatus.INCORRECT,
        severity=Severity.LOW, deviation_message="", correction_message="",
    )
    assert aggregate_status([uncertain, incorrect]) == PostureStatus.INCORRECT
    assert aggregate_status([uncertain]) == PostureStatus.UNCERTAIN
    assert aggregate_status([]) == PostureStatus.UNCERTAIN


def test_feedback_joins_observation_with_correction(chin_tucks):
    _, _, phase, outcomes = _evaluate(chin_tucks, CHIN_FORWARD)
    status = aggregate_status(outcomes)
    feedback = build_feedback(chin_tucks, status, outcomes)
    assert status == PostureStatus.INCORRECT
    assert len(feedback) == 1
    message = feedback[0]
    # Both halves matter: what the camera saw, and what to do about it.
    assert message == (
        "Your head is drifting forward. "
        "Stack your ear over your shoulder and lengthen the back of your neck."
    )


def test_uncertain_feedback_points_at_the_camera(chin_tucks):
    truncated = {k: v for k, v in CHIN_NEUTRAL.items() if k != "left_shoulder"}
    _, _, _, outcomes = _evaluate(chin_tucks, truncated)
    status = aggregate_status(outcomes)
    feedback = build_feedback(chin_tucks, status, outcomes)
    assert status == PostureStatus.UNCERTAIN
    assert feedback == [chin_tucks.feedback.uncertain]


def test_low_visibility_rule_fails_when_body_is_partly_seen(chin_tucks):
    coords = dict(CHIN_NEUTRAL)
    coords["left_hip"] = (0.5, 0.8, 0.0, 0.05)  # present but not trusted
    _, _, _, outcomes = _evaluate(chin_tucks, coords)
    visibility_rules = [o for o in outcomes if o.rule_id == "landmarks_visible"]
    assert visibility_rules and visibility_rules[0].status == PostureStatus.INCORRECT


def test_pose_frame_without_detection_is_not_evaluated(chin_tucks):
    frame = pose_frame({}, detected=False)
    assert frame.detected is False
    assert frame.landmarks == []
