"""Pure geometry checks — hand-computed values, no fixtures."""

import numpy as np
import pytest

from features.angles import (
    FeatureExtractor,
    angle_deg,
    clamp,
    distance,
    ema_smooth,
    is_within,
)


def test_right_angle_is_90():
    assert angle_deg((1.0, 0.0, 0.0), (0.0, 0.0, 0.0), (0.0, 1.0, 0.0)) == pytest.approx(90.0)


def test_collinear_opposite_is_180():
    assert angle_deg((-1.0, 0.0, 0.0), (0.0, 0.0, 0.0), (1.0, 0.0, 0.0)) == pytest.approx(180.0)


def test_coincident_points_return_zero_not_nan():
    # Degenerate input must read as "not measurable", never as 0-degree flexion
    # that a downstream rule would treat as a real measurement.
    assert angle_deg((0.5, 0.5, 0.0), (0.5, 0.5, 0.0), (1.0, 1.0, 0.0)) == 0.0


def test_angle_is_symmetric_about_the_vertex():
    a, b, c = (1.0, 2.0, 0.0), (0.0, 0.0, 0.0), (2.0, 1.0, 0.0)
    assert angle_deg(a, b, c) == pytest.approx(angle_deg(c, b, a))


def test_distance_is_3d():
    assert distance((0.0, 0.0, 0.0), (3.0, 4.0, 0.0)) == pytest.approx(5.0)
    assert distance((0.0, 0.0, 0.0), (0.0, 0.0, 2.0)) == pytest.approx(2.0)


def test_is_within_inclusive():
    assert is_within(5.0, 5.0, 10.0)
    assert is_within(10.0, 5.0, 10.0)
    assert not is_within(10.1, 5.0, 10.0)


def test_clamp_bounds():
    assert clamp(15.0, 0.0, 10.0) == 10.0
    assert clamp(-1.0, 0.0, 10.0) == 0.0


def test_ema_first_observation_passes_through():
    assert ema_smooth(None, 42.0, alpha=0.35) == 42.0


def test_ema_blends():
    assert ema_smooth(100.0, 0.0, alpha=0.5) == pytest.approx(50.0)


def test_extractor_returns_none_for_unseen_landmark():
    from schemas.landmarks import LandmarkPoint, PoseFrame

    frame = PoseFrame(
        detected=True,
        landmarks=[
            LandmarkPoint(name="left_hip", x=0.1, y=0.1, visibility=0.9, index=23),
            LandmarkPoint(name="left_knee", x=0.1, y=0.5, visibility=0.9, index=25),
        ],
    )

    class Spec:
        key = "knee_extension"
        points = ("left_hip", "left_knee", "left_ankle")

    features = FeatureExtractor(min_visibility=0.5).extract(frame, [Spec()])
    # left_ankle absent -> no measurement at all, not a fabricated 0 degrees.
    assert features.angle("knee_extension") is None
    assert features.confidence("knee_extension") == 0.0
    assert "left_ankle" in features.missing


def test_extractor_suppresses_low_visibility_angles():
    from schemas.landmarks import LandmarkPoint, PoseFrame

    frame = PoseFrame(
        detected=True,
        landmarks=[
            LandmarkPoint(name="left_hip", x=0.1, y=0.1, visibility=0.9, index=23),
            LandmarkPoint(name="left_knee", x=0.1, y=0.5, visibility=0.9, index=25),
            LandmarkPoint(name="left_ankle", x=0.1, y=0.9, visibility=0.1, index=27),
        ],
    )

    class Spec:
        key = "knee_extension"
        points = ("left_hip", "left_knee", "left_ankle")

    features = FeatureExtractor(min_visibility=0.5).extract(frame, [Spec()])
    assert features.angle("knee_extension") is None
    # confidence is still reported so the caller can see *why* it was dropped.
    assert features.confidence("knee_extension") == pytest.approx(0.1)
