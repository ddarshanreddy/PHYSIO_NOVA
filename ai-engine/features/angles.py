"""Module B — feature extraction.

Pure geometry helpers plus a :class:`FeatureExtractor` that turns a
:class:`~schemas.landmarks.PoseFrame` into the numeric features the analysis
modules consume.

Everything here is deterministic and side-effect free so it can be unit tested
against hand-computed values.
"""

from __future__ import annotations

from typing import Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np

from schemas.landmarks import LandmarkPoint, PoseFrame

Vec3 = Tuple[float, float, float]

__all__ = [
    "angle_deg",
    "angle_between",
    "distance",
    "distance_2d",
    "normalize",
    "ema_smooth",
    "is_within",
    "clamp",
    "FeatureExtractor",
    "FrameFeatures",
]


# --- primitive geometry ---------------------------------------------------------


def _as_vec(point: Sequence[float] | LandmarkPoint | np.ndarray) -> np.ndarray:
    if isinstance(point, LandmarkPoint):
        return np.array([point.x, point.y, point.z], dtype=np.float64)
    return np.asarray(point, dtype=np.float64)


def angle_deg(a, b, c, *, degrees: bool = True) -> float:
    """Interior angle ABC, in degrees, with the vertex at ``b``.

    Uses 3D vectors so depth movement (e.g. a chin tuck retracting along z)
    is not flattened away. Returns ``0.0`` for degenerate/coincident points —
    callers must treat that as "not measurable", not "fully flexed".
    """
    va = _as_vec(a) - _as_vec(b)
    vc = _as_vec(c) - _as_vec(b)
    na = float(np.linalg.norm(va))
    nc = float(np.linalg.norm(vc))
    if na < 1e-9 or nc < 1e-9:
        return 0.0
    cosine = float(np.dot(va, vc) / (na * nc))
    cosine = max(-1.0, min(1.0, cosine))
    value = float(np.arccos(cosine))
    return float(np.degrees(value)) if degrees else value


def angle_between(u, v, *, degrees: bool = True) -> float:
    """Angle between two vectors emanating from a common (implicit) origin."""
    uv = _as_vec(u)
    vv = _as_vec(v)
    nu = float(np.linalg.norm(uv))
    nv = float(np.linalg.norm(vv))
    if nu < 1e-9 or nv < 1e-9:
        return 0.0
    cosine = float(np.dot(uv, vv) / (nu * nv))
    cosine = max(-1.0, min(1.0, cosine))
    value = float(np.arccos(cosine))
    return float(np.degrees(value)) if degrees else value


def distance(a, b) -> float:
    """Euclidean distance in whatever unit the inputs use."""
    return float(np.linalg.norm(_as_vec(a) - _as_vec(b)))


def distance_2d(a, b) -> float:
    """Planar distance — ignores depth, useful for silhouette-style checks."""
    va, vb = _as_vec(a), _as_vec(b)
    return float(np.linalg.norm(va[:2] - vb[:2]))


def normalize(vector, eps: float = 1e-9) -> np.ndarray:
    v = _as_vec(vector)
    norm = float(np.linalg.norm(v))
    if norm < eps:
        return np.zeros_like(v)
    return v / norm


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def is_within(value: float, low: float, high: float, tolerance: float = 0.0) -> bool:
    """True when ``value`` sits inside ``[low-tol, high+tol]``."""
    return (low - tolerance) <= value <= (high + tolerance)


def ema_smooth(previous: Optional[float], current: float, alpha: float) -> float:
    """Exponential moving average; first observation passes straight through."""
    if previous is None:
        return current
    alpha = clamp(alpha, 0.0, 1.0)
    return float(alpha * current + (1.0 - alpha) * previous)


# --- extraction -----------------------------------------------------------------


class FrameFeatures:
    """Numeric snapshot of one pose frame."""

    __slots__ = ("angles", "angle_confidence", "distances", "missing", "mean_visibility")

    def __init__(
        self,
        angles: Dict[str, Optional[float]],
        angle_confidence: Dict[str, float],
        distances: Dict[str, Optional[float]],
        missing: List[str],
        mean_visibility: Optional[float],
    ) -> None:
        self.angles = angles
        self.angle_confidence = angle_confidence
        self.distances = distances
        self.missing = missing
        self.mean_visibility = mean_visibility

    def angle(self, key: str) -> Optional[float]:
        return self.angles.get(key)

    def confidence(self, key: str) -> Optional[float]:
        return self.angle_confidence.get(key)


class FeatureExtractor:
    """Applies the exercise's declared angle specs to a pose frame.

    An angle is only reported when **all three** of its landmarks are present
    and visible above ``min_visibility``; otherwise the value is ``None`` so no
    downstream rule can mistake a missing point for a real measurement.
    """

    def __init__(self, min_visibility: float = 0.5) -> None:
        self.min_visibility = min_visibility

    def extract(
        self,
        frame: PoseFrame,
        angle_specs: Iterable = (),
        distance_specs: Iterable = (),
        frame_index: Optional[int] = None,
    ) -> FrameFeatures:
        angles: Dict[str, Optional[float]] = {}
        angle_conf: Dict[str, float] = {}
        distances: Dict[str, Optional[float]] = {}
        missing: List[str] = []
        index = frame.by_name()

        for spec in angle_specs:
            key = getattr(spec, "key", None) or getattr(spec, "angle_key", None)
            points: Sequence[str] = getattr(spec, "points", ())
            if key is None:
                continue
            resolved: List[Optional[LandmarkPoint]] = []
            for name in points:
                point = index.get(name)
                if point is None:
                    missing.append(name)
                resolved.append(point)

            if any(p is None for p in resolved) or len(resolved) != 3:
                angles[key] = None
                angle_conf[key] = 0.0
                continue

            visibility = [
                p.visibility if p.visibility is not None else 1.0  # type: ignore[union-attr]
                for p in resolved
            ]
            conf = float(min(visibility))
            if conf < self.min_visibility:
                angles[key] = None
                angle_conf[key] = conf
                continue

            angles[key] = angle_deg(resolved[0], resolved[1], resolved[2])  # type: ignore[arg-type]
            angle_conf[key] = conf

        for spec in distance_specs:
            key = getattr(spec, "key", None)
            points: Sequence[str] = getattr(spec, "points", ())
            if key is None or len(points) != 2:
                continue
            a, b = index.get(points[0]), index.get(points[1])
            if a is None or b is None:
                distances[key] = None
                missing.extend(p for p, q in ((points[0], a), (points[1], b)) if q is None)
            else:
                distances[key] = distance(a, b)

        return FrameFeatures(
            angles=angles,
            angle_confidence=angle_conf,
            distances=distances,
            missing=sorted(set(missing)),
            mean_visibility=frame.mean_visibility,
        )
