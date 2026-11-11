"""Canonical MediaPipe Pose landmark topology (33 points) and frame containers.

mediapipe>=1.0 removed `mediapipe.python.solutions`, which used to expose
`PoseLandmark` names, so the topology is declared here explicitly. This is the
publicly documented MediaPipe Pose 33-point layout — indices are authoritative
and must not be renumbered.

    0-6   face (nose, eyes)
    7-10  ears / mouth
    11-22 arms and hands (left odd, right even)
    23-32 hips, legs and feet
"""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence

from pydantic import BaseModel, Field

POSE_LANDMARK_NAMES: List[str] = [
    "nose",
    "left_eye_inner",
    "left_eye",
    "left_eye_outer",
    "right_eye_inner",
    "right_eye",
    "right_eye_outer",
    "left_ear",
    "right_ear",
    "mouth_left",
    "mouth_right",
    "left_shoulder",
    "right_shoulder",
    "left_elbow",
    "right_elbow",
    "left_wrist",
    "right_wrist",
    "left_pinky",
    "right_pinky",
    "left_index",
    "right_index",
    "left_thumb",
    "right_thumb",
    "left_hip",
    "right_hip",
    "left_knee",
    "right_knee",
    "left_ankle",
    "right_ankle",
    "left_heel",
    "right_heel",
    "left_foot_index",
    "right_foot_index",
]

POSE_LANDMARK_COUNT = len(POSE_LANDMARK_NAMES)  # 33
_LANDMARK_INDEX: Dict[str, int] = {
    name: index for index, name in enumerate(POSE_LANDMARK_NAMES)
}

# Convenience aliases so exercise configs read naturally without inventing points.
LANDMARK_ALIASES: Dict[str, str] = {
    "shoulder_left": "left_shoulder",
    "shoulder_right": "right_shoulder",
    "hip_left": "left_hip",
    "hip_right": "right_hip",
    "knee_left": "left_knee",
    "knee_right": "right_knee",
    "ankle_left": "left_ankle",
    "ankle_right": "right_ankle",
    "elbow_left": "left_elbow",
    "elbow_right": "right_elbow",
    "wrist_left": "left_wrist",
    "wrist_right": "right_wrist",
    "ear_left": "left_ear",
    "ear_right": "right_ear",
}


def landmark_index(name: str) -> int:
    """Resolve a landmark name (or alias) to its topology index.

    Raises ``KeyError`` with the offending name so misconfiguration surfaces
    loudly instead of silently indexing the wrong point.
    """
    key = name.strip().lower()
    key = LANDMARK_ALIASES.get(key, key)
    if key not in _LANDMARK_INDEX:
        raise KeyError(
            f"Unknown pose landmark {name!r}. "
            f"Valid names: {', '.join(POSE_LANDMARK_NAMES)}"
        )
    return _LANDMARK_INDEX[key]


def is_valid_landmark(name: str) -> bool:
    try:
        landmark_index(name)
    except KeyError:
        return False
    return True


class LandmarkPoint(BaseModel):
    """One normalized body landmark with its detection confidence."""

    name: str
    # Normalized to the frame (0..1); x grows right, y grows down, z is depth.
    x: float
    y: float
    z: float = 0.0
    visibility: Optional[float] = Field(
        default=None,
        description="MediaPipe presence/visibility score in [0,1]; None when not provided.",
    )
    presence: Optional[float] = None
    index: int = -1

    @property
    def is_reliable(self) -> bool:
        return self.visibility is None or self.visibility > 0.0

    def point2(self) -> tuple[float, float]:
        return (self.x, self.y)

    def point3(self) -> tuple[float, float, float]:
        return (self.x, self.y, self.z)


class PoseFrame(BaseModel):
    """Everything the pose module extracts from one frame."""

    landmarks: List[LandmarkPoint] = Field(default_factory=list)
    world_landmarks: List[LandmarkPoint] = Field(
        default_factory=list,
        description="Metric (approx. meters) landmarks in hip-centered space when available.",
    )
    detected: bool = False
    image_width: int = 0
    image_height: int = 0
    frame_index: int = 0

    def by_name(self) -> Dict[str, LandmarkPoint]:
        return {lm.name: lm for lm in self.landmarks}

    def get(self, name: str) -> Optional[LandmarkPoint]:
        """Return a landmark by canonical name/alias, or None (never raises)."""
        try:
            idx = landmark_index(name)
        except KeyError:
            return None
        for lm in self.landmarks:
            if lm.index == idx:
                return lm
        return None

    def missing(self, required: Sequence[str]) -> List[str]:
        """Names from ``required`` that are absent from this frame."""
        present = {lm.index for lm in self.landmarks}
        out: List[str] = []
        for name in required:
            try:
                if landmark_index(name) not in present:
                    out.append(name)
            except KeyError:
                out.append(name)
        return out

    @property
    def mean_visibility(self) -> Optional[float]:
        values = [lm.visibility for lm in self.landmarks if lm.visibility is not None]
        if not values:
            return None
        return float(sum(values) / len(values))
