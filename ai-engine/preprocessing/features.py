"""Feature extraction for movement classification.

The classifier must answer *"which exercise is this?"* **before** it knows the
answer, so the feature space cannot depend on the exercise being tested. It is
therefore the **union** of every angle and distance declared anywhere in the
exercise catalog, plus scale-free landmark statistics — computed identically for
every clip regardless of its label.

Output is a single fixed-length vector per clip with ``NaN`` wherever a
measurement was genuinely unavailable (a landmark out of view, an angle whose
three points were not all visible). ``NaN`` is preserved end to end: the
scikit-learn gradient-boosting backend consumes it natively, and imputing would
turn "we could not see this" into a fabricated measurement.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Sequence, Tuple

import numpy as np

from features.angles import angle_deg, distance as distance_3d
from preprocessing.sequence import SequenceData
from schemas.landmarks import POSE_LANDMARK_NAMES, landmark_index

__all__ = [
    "AngleFeature",
    "DistanceFeature",
    "FeatureSpace",
    "frame_angles",
    "frame_distances",
    "vector_from_sequence",
]


@dataclass(frozen=True)
class AngleFeature:
    key: str
    points: Tuple[str, str, str]
    #: Display name. Differs from ``key`` only when two exercises declare the
    #: same key for *different* landmark triples (e.g. ``knee_extension`` on the
    #: left knee in one file and the right knee in another) — see
    #: :meth:`FeatureSpace.conflicts`.
    label: str = ""

    @property
    def feature_name(self) -> str:
        return self.label or self.key


@dataclass(frozen=True)
class DistanceFeature:
    key: str
    points: Tuple[str, str]
    label: str = ""

    @property
    def feature_name(self) -> str:
        return self.label or self.key


@dataclass(frozen=True)
class FeatureSpace:
    """The exact, ordered, reproducible feature vocabulary of a trained model."""

    angles: Tuple[AngleFeature, ...] = ()
    distances: Tuple[DistanceFeature, ...] = ()
    landmark_names: Tuple[str, ...] = tuple(POSE_LANDMARK_NAMES)
    min_visibility: float = 0.5

    # -- construction -------------------------------------------------------

    @classmethod
    def from_catalog(cls, registry, min_visibility: float = 0.5) -> "FeatureSpace":
        """Union of every angle/distance in the catalog.

        Entries are identified by ``(key, points)`` rather than by ``key``
        alone, because the catalog legitimately declares the same key for
        contralateral joints (``knee_extension`` appears on both knees). Where a
        key is ambiguous each variant gets a points-qualified ``label`` so the
        feature vector has one unambiguous meaning per column.
        """
        angle_pairs: Dict[Tuple[str, Tuple[str, ...]], None] = {}
        distance_pairs: Dict[Tuple[str, Tuple[str, ...]], None] = {}
        for definition in registry.all():
            for spec in definition.angles:
                angle_pairs[(spec.key, tuple(spec.points))] = None
            for spec in definition.distances:
                distance_pairs[(spec.key, tuple(spec.points))] = None

        return cls(
            angles=_labelled(angle_pairs, AngleFeature),
            distances=_labelled(distance_pairs, DistanceFeature),
            min_visibility=min_visibility,
        )

    @classmethod
    def from_dict(cls, raw: Dict) -> "FeatureSpace":
        return cls(
            angles=tuple(
                AngleFeature(a["key"], tuple(a["points"]), a.get("label", ""))
                for a in raw.get("angles", [])
            ),
            distances=tuple(
                DistanceFeature(d["key"], tuple(d["points"]), d.get("label", ""))
                for d in raw.get("distances", [])
            ),
            landmark_names=tuple(raw.get("landmarkNames") or POSE_LANDMARK_NAMES),
            min_visibility=float(raw.get("minVisibility", 0.5)),
        )

    def to_dict(self) -> Dict:
        return {
            "angles": [
                {"key": a.key, "points": list(a.points), "label": a.feature_name}
                for a in self.angles
            ],
            "distances": [
                {"key": d.key, "points": list(d.points), "label": d.feature_name}
                for d in self.distances
            ],
            "landmarkNames": list(self.landmark_names),
            "minVisibility": self.min_visibility,
        }

    def conflicts(self, registry) -> List[str]:
        """Keys declared with different landmark triples across exercises.

        Not fatal — the catalog itself resolves ``angle_key`` per exercise, so
        the analysis engine is unaffected. It only matters to a *global* feature
        vocabulary, which is why it is surfaced rather than silently resolved.
        """
        seen: Dict[str, Tuple[str, ...]] = {}
        problems: List[str] = []
        for definition in registry.all():
            for spec in definition.angles:
                points = tuple(spec.points)
                previous = seen.setdefault(spec.key, points)
                if previous != points:
                    problems.append(
                        f"angle {spec.key!r} declared as {previous} by one exercise "
                        f"and {points} by {definition.key}"
                    )
        return sorted(set(problems))

    # -- shape --------------------------------------------------------------

    @property
    def angle_count(self) -> int:
        return len(self.angles)

    @property
    def distance_count(self) -> int:
        return len(self.distances)

    @property
    def landmark_count(self) -> int:
        return len(self.landmark_names)

    @property
    def dimension(self) -> int:
        # per angle: mean/std/min/max/range/missing
        # per distance: mean/std/range/missing
        # per landmark: x.mean/y.mean/x.std/y.std/x.range/y.range
        # globals: frames, mean_visibility, visible_fraction, mean_speed
        return (
            6 * self.angle_count
            + 4 * self.distance_count
            + 6 * self.landmark_count
            + 4
        )

    def names(self) -> List[str]:
        """Ordered feature names — the contract a saved bundle records."""
        out: List[str] = []
        for angle in self.angles:
            out.extend(
                f"angle.{angle.feature_name}.{suffix}"
                for suffix in ("mean", "std", "min", "max", "range", "missing")
            )
        for dist in self.distances:
            out.extend(
                f"distance.{dist.feature_name}.{suffix}"
                for suffix in ("mean", "std", "range", "missing")
            )
        for name in self.landmark_names:
            out.extend(
                f"landmark.{name}.{suffix}"
                for suffix in ("x_mean", "y_mean", "x_std", "y_std", "x_range", "y_range")
            )
        out.extend(
            ("global.frames", "global.mean_visibility", "global.visible_fraction",
             "global.mean_speed")
        )
        return out


def _labelled(
    pairs: Dict[Tuple[str, Tuple[str, ...]], None],
    cls,
) -> Tuple:
    """Deterministically order ``(key, points)`` pairs and disambiguate labels.

    Sorted by ``(key, points)`` so the vocabulary does not depend on catalog file
    order; a key used with a single triple keeps its short name, a key used with
    several gets a points-qualified label for every variant (never just the
    second — otherwise the first variant's meaning would depend on ordering).
    """
    by_key: Dict[str, List[Tuple[str, ...]]] = {}
    for key, points in pairs:
        by_key.setdefault(key, []).append(points)

    ordered = sorted(pairs, key=lambda item: (item[0], item[1]))
    out = []
    for key, points in ordered:
        ambiguous = len(by_key[key]) > 1
        label = f"{key}__{'_'.join(points)}" if ambiguous else ""
        out.append(cls(key, points, label))
    return tuple(out)


# -- per-frame measurements ------------------------------------------------------


def frame_angles(
    landmarks: np.ndarray,
    visibility: np.ndarray,
    space: FeatureSpace,
) -> Dict[str, np.ndarray]:
    """Per-frame angle time series, ``NaN`` where a point was not visible."""
    count = landmarks.shape[0]
    out: Dict[str, np.ndarray] = {}
    for spec in space.angles:
        series = np.full(count, np.nan, dtype=np.float64)
        indices = [landmark_index(name) for name in spec.points]
        visible = np.all(visibility[:, indices] >= space.min_visibility, axis=1)
        for frame in np.nonzero(visible)[0]:
            points = [landmarks[frame, i] for i in indices]
            series[frame] = angle_deg(points[0], points[1], points[2])
        out[spec.feature_name] = series
    return out


def frame_distances(
    landmarks: np.ndarray,
    visibility: np.ndarray,
    space: FeatureSpace,
) -> Dict[str, np.ndarray]:
    """Per-frame distance time series, ``NaN`` where a point was not visible."""
    count = landmarks.shape[0]
    out: Dict[str, np.ndarray] = {}
    for spec in space.distances:
        series = np.full(count, np.nan, dtype=np.float64)
        indices = [landmark_index(name) for name in spec.points]
        visible = np.all(visibility[:, indices] >= space.min_visibility, axis=1)
        for frame in np.nonzero(visible)[0]:
            series[frame] = distance_3d(landmarks[frame, indices[0]], landmarks[frame, indices[1]])
        out[spec.feature_name] = series
    return out


# -- temporal statistics ---------------------------------------------------------


def _stats(series: np.ndarray) -> Tuple[float, float, float, float, float, float]:
    """mean/std/min/max/range/missing for one time series."""
    finite = series[np.isfinite(series)]
    missing = 1.0 - (finite.size / series.size) if series.size else 1.0
    if finite.size == 0:
        return (np.nan, np.nan, np.nan, np.nan, np.nan, float(missing))
    low = float(finite.min())
    high = float(finite.max())
    return (
        float(finite.mean()),
        float(finite.std(ddof=0)),
        low,
        high,
        high - low,
        float(missing),
    )


def _landmark_stats(landmarks: np.ndarray, visibility: np.ndarray, space: FeatureSpace) -> List[float]:
    out: List[float] = []
    for index, _name in enumerate(space.landmark_names):
        column = visibility[:, index] >= space.min_visibility
        x = landmarks[column, index, 0].astype(np.float64)
        y = landmarks[column, index, 1].astype(np.float64)
        if x.size == 0:
            out.extend([np.nan] * 6)
            continue
        out.extend(
            [
                float(x.mean()),
                float(y.mean()),
                float(x.std(ddof=0)),
                float(y.std(ddof=0)),
                float(x.max() - x.min()),
                float(y.max() - y.min()),
            ]
        )
    return out


def _mean_speed(landmarks: np.ndarray, visibility: np.ndarray, space: FeatureSpace) -> float:
    """Mean per-frame displacement of landmarks visible in both frames.

    Expressed in normalized units per frame, so it depends on the clip's frame
    rate only through ``frame_count`` — callers that care about wall-clock speed
    should scale by ``fps``.
    """
    if landmarks.shape[0] < 2:
        return float("nan")
    visible = visibility >= space.min_visibility
    both = visible[:-1] & visible[1:]
    if not both.any():
        return float("nan")
    delta = landmarks[1:] - landmarks[:-1]
    step = np.linalg.norm(delta[both], axis=-1)
    return float(step.mean())


def vector_from_sequence(data: SequenceData, space: FeatureSpace) -> np.ndarray:
    """Build the fixed-length feature vector for one clip."""
    landmarks = np.asarray(data.landmarks, dtype=np.float64)
    visibility = np.asarray(data.visibility, dtype=np.float64)
    if landmarks.shape[0] == 0:
        return np.full(space.dimension, np.nan, dtype=np.float32)

    values: List[float] = []
    for series in frame_angles(landmarks, visibility, space).values():
        values.extend(_stats(series))
    for series in frame_distances(landmarks, visibility, space).values():
        stats = _stats(series)
        values.extend((stats[0], stats[1], stats[4], stats[5]))   # mean/std/range/missing
    values.extend(_landmark_stats(landmarks, visibility, space))
    values.extend(
        [
            float(landmarks.shape[0]),
            float(visibility.mean()) if visibility.size else float("nan"),
            float((visibility >= space.min_visibility).mean()) if visibility.size else float("nan"),
            _mean_speed(landmarks, visibility, space),
        ]
    )

    vector = np.asarray(values, dtype=np.float32)
    if vector.shape[0] != space.dimension:
        raise RuntimeError(
            f"feature vector has {vector.shape[0]} entries, expected {space.dimension}"
        )
    return vector
