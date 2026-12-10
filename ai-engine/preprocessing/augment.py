"""Training-time augmentation.

Applied **only** to the train split, at fit time, from the stored normalized
sequences — never to val/test, and never written to disk. Every transform is
label-preserving by construction:

* ``mirror`` swaps left and right, so an exercise whose label depends on laterality
  would be wrong to use it — the catalog has none (all ten are bilateral or
  midline), and ``mirror`` is nevertheless opt-in per label via
  :class:`AugmentConfig.mirror_labels`.
* ``noise`` perturbs coordinates by a fraction of the body scale; small enough
  to stay inside the same posture class.
* ``temporal_jitter`` crops a random window and resamples it back to the original
  length, so the model cannot memorise a clip's exact duration.
* ``limb_scale`` scales the limbs about the torso origin, covering body-proportion
  variation without changing joint angles.

Augmentation never runs on validation or test data: tuning against augmented
validation data measures the augmentation, not the model.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import List, Optional, Sequence

import numpy as np

from preprocessing.normalize import mirror_landmarks
from preprocessing.sequence import SequenceData

__all__ = ["AugmentConfig", "augment_sequence", "AUGMENT_NAMES"]


AUGMENT_NAMES: Sequence[str] = ("mirror", "noise", "temporal_jitter", "limb_scale")


@dataclass
class AugmentConfig:
    #: Copies generated per original sequence (0 disables augmentation).
    copies: int = 2
    noise_std: float = 0.01            # fraction of body scale
    jitter_fraction: float = 0.15      # fraction of frames that may be dropped
    limb_scale_range: float = 0.10     # +/- 10 % limb length
    mirror: bool = True
    mirror_labels: Sequence[str] = field(default_factory=tuple)  # empty => all labels
    seed: int = 42

    def __post_init__(self) -> None:
        if self.copies < 0:
            raise ValueError("copies must be >= 0")
        if self.noise_std < 0 or self.jitter_fraction < 0 or self.limb_scale_range < 0:
            raise ValueError("augmentation magnitudes must be >= 0")
        if not 0 <= self.jitter_fraction < 1:
            raise ValueError("jitter_fraction must be in [0, 1)")

    @property
    def enabled(self) -> bool:
        if self.copies <= 0:
            return False
        return bool(
            self.mirror
            or self.noise_std > 0
            or self.jitter_fraction > 0
            or self.limb_scale_range > 0
        )

    def allows_mirror(self, label: str) -> bool:
        if not self.mirror:
            return False
        if not self.mirror_labels:
            return True
        return label in self.mirror_labels


def _mirror_copy(data: SequenceData) -> SequenceData:
    out = data.copy()
    out.landmarks = mirror_landmarks(data.landmarks)
    if data.world_landmarks is not None:
        out.world_landmarks = mirror_landmarks(data.world_landmarks)
    out.meta = dict(data.meta)
    out.meta["augmented"] = "mirror"
    return out


def _noise_copy(data: SequenceData, rng: random.Random, std: float) -> SequenceData:
    out = data.copy()
    scale = _body_scale(out.landmarks)
    sigma = std * scale
    jitter = np.asarray(
        [[rng.gauss(0.0, sigma) for _ in range(3)] for _ in range(out.frame_count)],
        dtype=np.float32,
    )
    out.landmarks = out.landmarks + jitter[:, None, :]
    out.meta = dict(data.meta)
    out.meta["augmented"] = "noise"
    return out


def _jitter_copy(data: SequenceData, rng: random.Random, fraction: float) -> SequenceData:
    total = data.frame_count
    keep = max(2, int(round(total * (1.0 - fraction))))
    if keep >= total:
        return data.copy()
    start = rng.randint(0, total - keep)
    window = np.linspace(start, start + keep - 1, total)
    indices = np.clip(np.round(window).astype(int), 0, total - 1)

    out = data.copy()
    out.landmarks = data.landmarks[indices]
    out.visibility = data.visibility[indices]
    if data.world_landmarks is not None:
        out.world_landmarks = data.world_landmarks[indices]
    out.meta = dict(data.meta)
    out.meta["augmented"] = "temporal_jitter"
    return out


def _scale_copy(data: SequenceData, rng: random.Random, spread: float) -> SequenceData:
    out = data.copy()
    factor = rng.uniform(1.0 - spread, 1.0 + spread)
    origin = _torso_origin(out.landmarks, out.visibility)
    out.landmarks = ((out.landmarks - origin) * factor + origin).astype(np.float32)
    out.meta = dict(data.meta)
    out.meta["augmented"] = "limb_scale"
    return out


def _body_scale(landmarks: np.ndarray) -> float:
    """Shoulder-to-hip distance, or 1.0 when neither is reliable."""
    try:
        from schemas.landmarks import landmark_index

        shoulders = [landmark_index("left_shoulder"), landmark_index("right_shoulder")]
        hips = [landmark_index("left_hip"), landmark_index("right_hip")]
        shoulder = landmarks[:, shoulders, :].mean(axis=1)
        hip = landmarks[:, hips, :].mean(axis=1)
        measured = float(np.linalg.norm(shoulder - hip, axis=-1).mean())
        return measured if measured > 1e-6 else 1.0
    except Exception:
        return 1.0


def _torso_origin(landmarks: np.ndarray, visibility: np.ndarray) -> np.ndarray:
    from schemas.landmarks import landmark_index

    hip_idx = [landmark_index("left_hip"), landmark_index("right_hip")]
    visible = visibility[:, hip_idx].mean(axis=1) > 0.5
    if visible.any():
        return landmarks[visible][:, hip_idx, :].mean(axis=(0, 1))
    return landmarks.mean(axis=(0, 1))


def augment_sequence(
    data: SequenceData,
    label: str,
    config: AugmentConfig,
    rng: Optional[random.Random] = None,
) -> List[SequenceData]:
    """Return ``config.copies`` label-preserving variants of ``data``.

    Transform choice is drawn per copy from a seeded RNG, so a training run is
    reproducible while still presenting different variants across epochs.
    """
    if not config.enabled or config.copies == 0:
        return []
    rng = rng or random.Random(config.seed)

    available: List[str] = []
    if config.allows_mirror(label):
        available.append("mirror")
    if config.noise_std > 0:
        available.append("noise")
    if config.jitter_fraction > 0 and data.frame_count > 2:
        available.append("temporal_jitter")
    if config.limb_scale_range > 0:
        available.append("limb_scale")
    if not available:
        return []

    variants: List[SequenceData] = []
    for _ in range(config.copies):
        choice = rng.choice(available)
        if choice == "mirror":
            variant = _mirror_copy(data)
        elif choice == "noise":
            variant = _noise_copy(data, rng, config.noise_std)
        elif choice == "temporal_jitter":
            variant = _jitter_copy(data, rng, config.jitter_fraction)
        else:
            variant = _scale_copy(data, rng, config.limb_scale_range)
        variants.append(variant)
    return variants
