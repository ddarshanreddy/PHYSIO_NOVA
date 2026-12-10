"""Coordinate normalization and mirroring.

Two transforms, both required before features are computed:

* **Torso normalization** removes subject scale and camera framing so that a
  shoulder angle measured on a tall patient in a wide frame matches the same
  angle on a short patient in a tight frame. Translation is removed by
  centreing on the mid-hip, scale by dividing through by the shoulder-to-hip
  length.
* **Mirroring** produces a left/right swapped copy for augmentation. It must
  swap the landmark *names* as well as negate x, otherwise "left shoulder"
  silently starts describing the right shoulder and every downstream angle
  changes meaning.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

import numpy as np

from preprocessing.sequence import SequenceData
from schemas.landmarks import POSE_LANDMARK_NAMES, landmark_index

__all__ = [
    "Normalizer",
    "mirror_landmarks",
    "LANDMARK_SWAP",
]

# Left/right pairs in the MediaPipe 33-point layout. Unpaired points (nose,
# ears, hips, ankles…) are midline or near-midline and are handled separately.
_LEFT_RIGHT: Tuple[Tuple[str, str], ...] = (
    ("left_eye_inner", "right_eye_inner"),
    ("left_eye", "right_eye"),
    ("left_eye_outer", "right_eye_outer"),
    ("left_ear", "right_ear"),
    ("mouth_left", "mouth_right"),
    ("left_shoulder", "right_shoulder"),
    ("left_elbow", "right_elbow"),
    ("left_wrist", "right_wrist"),
    ("left_pinky", "right_pinky"),
    ("left_index", "right_index"),
    ("left_thumb", "right_thumb"),
    ("left_hip", "right_hip"),
    ("left_knee", "right_knee"),
    ("left_ankle", "right_ankle"),
    ("left_heel", "right_heel"),
    ("left_foot_index", "right_foot_index"),
)

#: index -> index, used by :func:`mirror_landmarks`.
LANDMARK_SWAP: Dict[int, int] = {
    landmark_index(left): landmark_index(right) for left, right in _LEFT_RIGHT
}
# Every pair maps both ways.
LANDMARK_SWAP.update({v: k for k, v in list(LANDMARK_SWAP.items())})

#: Midline points that must not be swapped (they have no contralateral twin).
_MIDLINE = tuple(
    name for name in POSE_LANDMARK_NAMES if landmark_index(name) not in LANDMARK_SWAP
)

#: Fallback body scale when neither shoulder nor hip landmarks are visible.
_FALLBACK_SCALE = 1.0


class Normalizer:
    """Torso-centric normalization of a landmark sequence."""

    def __init__(self, mode: str = "torso", min_visibility: float = 0.5) -> None:
        if mode not in ("torso", "image"):
            raise ValueError(f"unknown normalization mode {mode!r}; expected 'torso' or 'image'")
        self.mode = mode
        self.min_visibility = min_visibility

    # -- reference frame ----------------------------------------------------

    def reference(
        self, landmarks: np.ndarray, visibility: np.ndarray
    ) -> Tuple[np.ndarray, float]:
        """Reference for a single frame. See :meth:`_reference` for the flag."""
        origin, scale, _usable = self._reference(landmarks, visibility)
        return origin, scale

    def _reference(
        self, landmarks: np.ndarray, visibility: np.ndarray
    ) -> Tuple[np.ndarray, float, bool]:
        """Return ``(origin, scale, usable)`` for a single frame.

        ``landmarks`` is ``[33, 3]`` and ``visibility`` is ``[33]``. ``origin``
        is the mid-hip (or mid-shoulder when hips are missing); ``scale`` is the
        shoulder-to-hip distance. ``usable`` is False when no torso landmark
        cleared the visibility gate — such frames are excluded from the
        sequence-level median rather than contributing a fake identity transform.
        """
        origin = np.zeros(3, dtype=np.float64)
        scale = _FALLBACK_SCALE

        def point(name: str) -> Optional[np.ndarray]:
            idx = landmark_index(name)
            if visibility[idx] < self.min_visibility:
                return None
            return np.asarray(landmarks[idx], dtype=np.float64)

        shoulders = [p for p in (point("left_shoulder"), point("right_shoulder")) if p is not None]
        hips = [p for p in (point("left_hip"), point("right_hip")) if p is not None]

        if hips:
            origin = np.mean(hips, axis=0)
        elif shoulders:
            origin = np.mean(shoulders, axis=0)

        if shoulders and hips:
            measured = float(np.linalg.norm(np.mean(shoulders, axis=0) - origin))
            if measured > 1e-6:
                scale = measured

        return origin, scale, bool(shoulders or hips)

    def sequence_reference(
        self, landmarks: np.ndarray, visibility: np.ndarray
    ) -> Tuple[np.ndarray, float]:
        """Reference frame for a whole sequence ``[T, 33, 3]`` / ``[T, 33]``.

        Normalizing each frame independently would let a briefly occluded hip
        rescale that frame and inject artificial motion into the landmark
        statistics. Instead the per-frame references are combined with a median
        over the frames where the torso was actually visible, so one bad frame
        cannot move the whole clip.
        """
        origins: List[np.ndarray] = []
        scales: List[float] = []
        for frame in range(landmarks.shape[0]):
            origin, scale, usable = self._reference(landmarks[frame], visibility[frame])
            if usable:
                origins.append(origin)
                scales.append(scale)

        if not origins:
            return np.zeros(3, dtype=np.float64), _FALLBACK_SCALE
        return np.median(np.stack(origins), axis=0), float(np.median(scales))

    def apply(self, data: SequenceData) -> SequenceData:
        """Return a normalized copy. ``image`` mode is a no-op passthrough."""
        if self.mode == "image":
            return data.copy()

        landmarks = np.asarray(data.landmarks, dtype=np.float64)
        visibility = np.asarray(data.visibility, dtype=np.float64)
        origin, scale = self.sequence_reference(landmarks, visibility)
        normalized = data.copy()
        normalized.landmarks = ((landmarks - origin) / scale).astype(np.float32)
        normalized.meta = dict(data.meta)
        normalized.meta["normalization"] = self.mode
        return normalized


# --- mirroring -----------------------------------------------------------------


def mirror_landmarks(landmarks: np.ndarray) -> np.ndarray:
    """Return a left/right mirrored copy: negate x, then swap contralateral pairs.

    ``landmarks`` is ``[T, 33, 3]`` or ``[33, 3]``. Applied *before* any
    per-exercise angle is computed so the mirrored copy is geometrically
    consistent rather than a negated image with mismatched labels.
    """
    array = np.asarray(landmarks, dtype=np.float32)
    single = array.ndim == 2
    seq = array[np.newaxis, ...] if single else array
    if seq.shape[1] != len(POSE_LANDMARK_NAMES) or seq.shape[2] != 3:
        raise ValueError(f"expected [T,33,3], got {array.shape}")

    out = seq.copy()
    out[..., 0] = -out[..., 0]

    left_idx = [landmark_index(left) for left, _ in _LEFT_RIGHT]
    right_idx = [landmark_index(right) for _, right in _LEFT_RIGHT]
    # Gather the current left slots, then overwrite them with their right twins.
    left_values = out[:, left_idx, :].copy()
    out[:, left_idx, :] = out[:, right_idx, :]
    out[:, right_idx, :] = left_values

    return out[0] if single else out
