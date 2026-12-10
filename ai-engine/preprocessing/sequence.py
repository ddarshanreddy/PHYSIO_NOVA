"""Read/write of the canonical per-clip landmark sequence (``.npz``).

This is the hand-off format between pose extraction and everything downstream:
a fixed-shape, compressed, self-describing array that survives a process restart
and can be validated without MediaPipe. See ``datasets/README.md`` §4.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

import numpy as np

from schemas.landmarks import POSE_LANDMARK_COUNT

__all__ = [
    "SequenceError",
    "SequenceData",
    "write_sequence",
    "load_sequence",
    "shape_errors",
]


class SequenceError(ValueError):
    """Raised when a sequence file is missing, unreadable or malformed."""


@dataclass
class SequenceData:
    """One clip's worth of per-frame landmarks."""

    landmarks: np.ndarray                 # float32 [T, 33, 3]
    visibility: np.ndarray                # float32 [T, 33]
    fps: float = 0.0
    image_width: int = 0
    image_height: int = 0
    world_landmarks: Optional[np.ndarray] = None   # float32 [T, 33, 3]
    meta: dict = field(default_factory=dict)

    @property
    def frame_count(self) -> int:
        return int(self.landmarks.shape[0])

    @property
    def is_empty(self) -> bool:
        return self.frame_count == 0

    def copy(self) -> "SequenceData":
        return SequenceData(
            landmarks=self.landmarks.copy(),
            visibility=self.visibility.copy(),
            fps=self.fps,
            image_width=self.image_width,
            image_height=self.image_height,
            world_landmarks=None if self.world_landmarks is None else self.world_landmarks.copy(),
            meta=dict(self.meta),
        )


def shape_errors(data: SequenceData) -> List[str]:
    """Structural problems that make a sequence unusable. Empty list == valid."""
    problems: List[str] = []
    landmarks = data.landmarks
    visibility = data.visibility

    if not isinstance(landmarks, np.ndarray) or landmarks.ndim != 3:
        problems.append(f"landmarks must be [T,33,3], got {type(landmarks).__name__}"
                        f"{getattr(landmarks, 'shape', '')}")
        return problems

    if landmarks.shape[1] != POSE_LANDMARK_COUNT or landmarks.shape[2] != 3:
        problems.append(
            f"landmarks must have 33 landmarks x 3 coords, got {landmarks.shape[1:]} "
            f"(expected ({POSE_LANDMARK_COUNT}, 3))"
        )

    if not isinstance(visibility, np.ndarray) or visibility.ndim != 2:
        problems.append(f"visibility must be [T,33], got {type(visibility).__name__}"
                        f"{getattr(visibility, 'shape', '')}")
    elif visibility.shape != landmarks.shape[:2]:
        problems.append(
            f"visibility shape {visibility.shape} does not match landmarks {landmarks.shape[:2]}"
        )

    if landmarks.shape[0] == 0:
        problems.append("sequence contains zero frames")

    if data.world_landmarks is not None:
        if data.world_landmarks.shape != landmarks.shape:
            problems.append(
                f"world_landmarks shape {data.world_landmarks.shape} does not match "
                f"landmarks {landmarks.shape}"
            )

    if not np.isfinite(landmarks).all():
        problems.append("landmarks contain NaN or infinity")
    if not np.isfinite(visibility).all():
        problems.append("visibility contains NaN or infinity")

    return problems


def write_sequence(
    path: Path,
    data: SequenceData,
    *,
    validate: bool = True,
) -> Path:
    """Persist a sequence, optionally refusing to write a structurally bad one."""
    if validate:
        problems = shape_errors(data)
        if problems:
            raise SequenceError(f"refusing to write invalid sequence: {'; '.join(problems)}")

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    arrays = {
        "landmarks": np.asarray(data.landmarks, dtype=np.float32),
        "visibility": np.asarray(data.visibility, dtype=np.float32),
        "fps": np.float32(data.fps),
        "imageWidth": np.int32(data.image_width),
        "imageHeight": np.int32(data.image_height),
    }
    if data.world_landmarks is not None:
        arrays["world_landmarks"] = np.asarray(data.world_landmarks, dtype=np.float32)
    np.savez_compressed(path, **arrays)
    return path


def load_sequence(path: Path) -> SequenceData:
    """Load a sequence, translating every failure mode into ``SequenceError``."""
    path = Path(path)
    if not path.exists():
        raise SequenceError(f"sequence file not found: {path}")
    try:
        with np.load(path, allow_pickle=False) as handle:
            required = {"landmarks", "visibility"}
            missing = required - set(handle.files)
            if missing:
                raise SequenceError(
                    f"{path}: missing required array(s) {sorted(missing)}"
                )
            data = SequenceData(
                landmarks=np.asarray(handle["landmarks"], dtype=np.float32),
                visibility=np.asarray(handle["visibility"], dtype=np.float32),
                fps=float(handle["fps"]) if "fps" in handle.files else 0.0,
                image_width=int(handle["imageWidth"]) if "imageWidth" in handle.files else 0,
                image_height=int(handle["imageHeight"]) if "imageHeight" in handle.files else 0,
                world_landmarks=(
                    np.asarray(handle["world_landmarks"], dtype=np.float32)
                    if "world_landmarks" in handle.files
                    else None
                ),
            )
    except SequenceError:
        raise
    except (OSError, ValueError, KeyError) as exc:
        raise SequenceError(f"{path}: could not be read as a sequence file ({exc})") from exc

    problems = shape_errors(data)
    if problems:
        raise SequenceError(f"{path}: {'; '.join(problems)}")
    return data
