"""Synthetic fixture dataset generator.

**This data is not clinical and is never presented as such.** It exists so the
preprocessing and training pipeline can be executed, tested and reviewed before
MobiPhysio is obtained — see ``datasets/README.md``.

Each clip is a procedurally animated 33-point stick figure: a base standing
pose perturbed by a per-exercise sinusoidal displacement of the joints that
exercise actually moves, plus per-subject scale/offset/phase and sensor noise.
That gives every class a distinct, reproducible feature signature — enough to
verify that the classifier learns *something* and that the plumbing works, and
nothing more.

Run standalone to materialise a fixture dataset::

    python -m preprocessing.synthetic --root datasets/fixtures --subjects 6
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Dict, Optional, Sequence, Tuple

import numpy as np

from preprocessing.manifest import ClipRecord, DatasetManifest
from preprocessing.sequence import SequenceData, write_sequence
from schemas.landmarks import POSE_LANDMARK_COUNT, POSE_LANDMARK_NAMES, landmark_index

__all__ = ["make_synthetic_dataset", "BASE_POSE", "EXERCISE_TARGETS"]

# --- base pose ----------------------------------------------------------------
# Frontal standing figure in normalized image coordinates (x right, y down).
BASE_POSE: Dict[str, Tuple[float, float, float]] = {
    "nose": (0.500, 0.130, 0.00),
    "left_eye_inner": (0.515, 0.115, 0.00),
    "left_eye": (0.525, 0.112, 0.00),
    "left_eye_outer": (0.535, 0.115, 0.00),
    "right_eye_inner": (0.485, 0.115, 0.00),
    "right_eye": (0.475, 0.112, 0.00),
    "right_eye_outer": (0.465, 0.115, 0.00),
    "left_ear": (0.550, 0.130, 0.00),
    "right_ear": (0.450, 0.130, 0.00),
    "mouth_left": (0.515, 0.160, 0.00),
    "mouth_right": (0.485, 0.160, 0.00),
    "left_shoulder": (0.570, 0.300, 0.00),
    "right_shoulder": (0.430, 0.300, 0.00),
    "left_elbow": (0.630, 0.470, 0.00),
    "right_elbow": (0.370, 0.470, 0.00),
    "left_wrist": (0.670, 0.640, 0.00),
    "right_wrist": (0.330, 0.640, 0.00),
    "left_pinky": (0.685, 0.675, 0.00),
    "right_pinky": (0.315, 0.675, 0.00),
    "left_index": (0.675, 0.685, 0.00),
    "right_index": (0.325, 0.685, 0.00),
    "left_thumb": (0.655, 0.670, 0.00),
    "right_thumb": (0.345, 0.670, 0.00),
    "left_hip": (0.550, 0.570, 0.00),
    "right_hip": (0.450, 0.570, 0.00),
    "left_knee": (0.555, 0.750, 0.00),
    "right_knee": (0.445, 0.750, 0.00),
    "left_ankle": (0.555, 0.930, 0.00),
    "right_ankle": (0.445, 0.930, 0.00),
    "left_heel": (0.535, 0.955, 0.00),
    "right_heel": (0.425, 0.955, 0.00),
    "left_foot_index": (0.585, 0.955, 0.00),
    "right_foot_index": (0.475, 0.955, 0.00),
}

_HEAD = (
    "nose", "left_eye_inner", "left_eye", "left_eye_outer",
    "right_eye_inner", "right_eye", "right_eye_outer",
    "left_ear", "right_ear", "mouth_left", "mouth_right",
)
_LEFT_ARM = ("left_elbow", "left_wrist", "left_pinky", "left_index", "left_thumb")
_RIGHT_ARM = ("right_elbow", "right_wrist", "right_pinky", "right_index", "right_thumb")
_LEFT_LEG = ("left_knee", "left_ankle", "left_heel", "left_foot_index")
_RIGHT_LEG = ("right_knee", "right_ankle", "right_heel", "right_foot_index")
_HANDS = _LEFT_ARM + _RIGHT_ARM
_FEET = _LEFT_LEG + _RIGHT_LEG
_PELVIS = ("left_hip", "right_hip")

#: label -> (landmark group, axis, amplitude, cycles per clip).
#: The group is the set of points the exercise actually moves; everything else
#: stays at the base pose, which is what makes the classes separable.
EXERCISE_TARGETS: Dict[str, Tuple[Sequence[str], str, float, float]] = {
    "chin_tucks": (_HEAD, "x", 0.055, 1.5),
    "wall_angels": (_HANDS, "y", 0.110, 1.5),
    "pelvic_tilts": (_PELVIS, "y", 0.035, 2.0),
    "ankle_alphabet": (("left_foot_index", "right_foot_index"), "x", 0.035, 3.0),
    "pendulum_exercise": (_LEFT_LEG, "x", 0.085, 2.0),
    "piriformis_stretch": (("left_ankle", "left_heel", "left_foot_index"), "x", 0.070, 1.0),
    "side_leg_raises": (("left_knee", "left_ankle", "left_heel", "left_foot_index"), "x", 0.090, 1.5),
    "straight_leg_raises": (("left_knee", "left_ankle", "left_heel", "left_foot_index"), "y", 0.110, 1.5),
    "towel_stretch": (_HANDS, "y", 0.090, 1.0),
    "wrist_extensor_stretch": (_HANDS, "y", 0.045, 2.5),
}

#: Secondary axis so classes that share a primary axis stay distinguishable.
_EXERCISE_SECONDARY: Dict[str, Tuple[str, float]] = {
    "ankle_alphabet": ("y", 0.035),
    "piriformis_stretch": ("y", 0.050),
    "pendulum_exercise": ("y", 0.020),
    "pelvic_tilts": ("x", 0.020),
    "side_leg_raises": ("y", 0.030),
}

_AXIS_INDEX = {"x": 0, "y": 1, "z": 2}


def _base_array() -> np.ndarray:
    array = np.zeros((POSE_LANDMARK_COUNT, 3), dtype=np.float64)
    for name in POSE_LANDMARK_NAMES:
        array[landmark_index(name)] = BASE_POSE[name]
    return array


def _animate(label: str, phase: float) -> np.ndarray:
    """Displace the base pose for one phase value in [0, 1)."""
    landmarks = _base_array()
    target = EXERCISE_TARGETS.get(label)
    if target is None:
        return landmarks

    group, axis, amplitude, cycles = target
    value = amplitude * np.sin(2.0 * np.pi * cycles * phase)
    for name in group:
        landmarks[landmark_index(name), _AXIS_INDEX[axis]] += value

    secondary = _EXERCISE_SECONDARY.get(label)
    if secondary is not None:
        second_axis, second_amplitude = secondary
        landmarks[:, _AXIS_INDEX[second_axis]] += second_amplitude * np.sin(
            2.0 * np.pi * cycles * phase + np.pi / 3.0
        )
    return landmarks


def _render_clip(
    label: str,
    frames: int,
    rng: np.random.Generator,
    *,
    scale: float,
    offset: Tuple[float, float],
    phase_offset: float,
    noise_std: float,
    dropout_rate: float,
) -> SequenceData:
    coords = np.empty((frames, POSE_LANDMARK_COUNT, 3), dtype=np.float64)
    visibility = np.full((frames, POSE_LANDMARK_COUNT), 0.92, dtype=np.float64)

    origin = _base_array().mean(axis=0)
    for frame in range(frames):
        phase = (frame / max(frames - 1, 1) + phase_offset) % 1.0
        pose = _animate(label, phase)
        # Per-subject scale + translation about the torso origin.
        pose = (pose - origin) * scale + origin
        pose[:, 0] += offset[0]
        pose[:, 1] += offset[1]
        coords[frame] = pose

    if noise_std > 0:
        coords += rng.normal(0.0, noise_std, size=coords.shape)

    if dropout_rate > 0:
        dropped = rng.random(visibility.shape) < dropout_rate
        visibility[dropped] = 0.15

    coords = np.clip(coords, -0.5, 1.5).astype(np.float32)
    return SequenceData(
        landmarks=coords,
        visibility=visibility.astype(np.float32),
        fps=30.0,
        image_width=640,
        image_height=480,
        meta={"synthetic": True, "label": label},
    )


def make_synthetic_dataset(
    root: Path,
    *,
    labels: Optional[Sequence[str]] = None,
    subjects: int = 6,
    clips_per_subject: Optional[int] = None,
    frames: int = 60,
    seed: int = 7,
    noise_std: float = 0.004,
    dropout_rate: float = 0.04,
    overwrite: bool = True,
) -> DatasetManifest:
    """Materialise a fixture dataset under ``root`` and return its manifest.

    Every subject receives every label (round-robin from a subject-specific
    offset), so a subject-grouped split can put each class in all three splits —
    otherwise the split summary would warn about labels missing from train.
    """
    root = Path(root)
    if labels is None:
        from exercises.registry import load_registry

        labels = load_registry().keys()
    labels = list(labels)
    if not labels:
        raise ValueError("no labels supplied")
    if subjects < 1:
        raise ValueError("subjects must be >= 1")

    per_subject = clips_per_subject or len(labels)
    if per_subject < 1:
        raise ValueError("clips_per_subject must be >= 1")

    rng = np.random.default_rng(seed)
    manifest = DatasetManifest(
        dataset_name="synthetic_fixture",
        root=root,
        source="preprocessing/synthetic.py — procedurally generated, NOT clinical data",
    )

    sequences_dir = root / "sequences"
    if overwrite and sequences_dir.exists():
        for stale in sequences_dir.glob("*.npz"):
            stale.unlink()

    for subject_index in range(subjects):
        subject_id = f"s{subject_index + 1:02d}"
        scale = float(rng.uniform(0.92, 1.08))
        offset = (float(rng.normal(0.0, 0.01)), float(rng.normal(0.0, 0.01)))
        phase_offset = float(rng.uniform(0.0, 1.0))

        for clip_index in range(per_subject):
            label = labels[(clip_index + subject_index) % len(labels)]
            clip_id = f"{subject_id}_{label}_{clip_index:03d}"
            data = _render_clip(
                label,
                frames,
                rng,
                scale=scale,
                offset=offset,
                phase_offset=phase_offset + clip_index * 0.11,
                noise_std=noise_std,
                dropout_rate=dropout_rate,
            )
            relative = f"sequences/{clip_id}.npz"
            write_sequence(root / relative, data)

            digest = hashlib.sha256(data.landmarks.tobytes()).hexdigest()
            manifest.clips.append(
                ClipRecord(
                    clip_id=clip_id,
                    subject_id=subject_id,
                    exercise_key=label,
                    media_path=None,
                    sequence_path=relative,
                    frame_count=frames,
                    fps=30.0,
                    camera_position="frontal",
                    sha256=digest,
                    split=None,
                    meta={"synthetic": True},
                )
            )

    manifest.save(root / "manifest.json")
    return manifest


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Generate a synthetic fixture dataset")
    parser.add_argument("--root", type=Path, default=Path("datasets/fixtures"))
    parser.add_argument("--subjects", type=int, default=6)
    parser.add_argument("--clips-per-subject", type=int, default=None)
    parser.add_argument("--frames", type=int, default=60)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--labels", nargs="*", default=None)
    args = parser.parse_args(argv)

    manifest = make_synthetic_dataset(
        args.root,
        labels=args.labels,
        subjects=args.subjects,
        clips_per_subject=args.clips_per_subject,
        frames=args.frames,
        seed=args.seed,
    )
    print(
        json.dumps(
            {
                "root": str(args.root),
                "clips": len(manifest),
                "subjects": manifest.subjects(),
                "labels": manifest.labels(),
                "warning": "synthetic fixture data — not clinical",
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
