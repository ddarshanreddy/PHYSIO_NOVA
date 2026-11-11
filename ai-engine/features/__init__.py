"""Module B — feature extraction (joint angles, alignment, temporal signals)."""

from features.angles import (
    FeatureExtractor,
    FrameFeatures,
    angle_between,
    angle_deg,
    clamp,
    distance,
    distance_2d,
    ema_smooth,
    is_within,
    normalize,
)

__all__ = [
    "FeatureExtractor",
    "FrameFeatures",
    "angle_between",
    "angle_deg",
    "clamp",
    "distance",
    "distance_2d",
    "ema_smooth",
    "is_within",
    "normalize",
]
