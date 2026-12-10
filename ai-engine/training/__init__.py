"""Module G — model training.

    preprocessing.features.npz
        -> training.dataset   load + audit the partition
        -> training.model     fit a fixed-label-space classifier
        -> training.evaluate  score train/val/test, with and without rejection
        -> training.export    bundle + SHA-256 + registry entry
        -> training.train     orchestrate the above, reproducibly

Run it with ``python -m training --data <features.npz>``. torch is **not** a
dependency; see ``requirements.txt`` for why and for the upgrade path.
"""

from __future__ import annotations

from training.dataset import DatasetError, FeatureMatrix
from training.evaluate import SplitEvaluation, evaluate_dataset, evaluate_split
from training.export import BundleError, BundleInfo, find_bundle, load_bundle
from training.model import ModelConfig, ModelError, MovementClassifier
from training.train import TrainConfig, TrainError, TrainingReport, train

__all__ = [
    "DatasetError",
    "FeatureMatrix",
    "SplitEvaluation",
    "evaluate_dataset",
    "evaluate_split",
    "BundleError",
    "BundleInfo",
    "find_bundle",
    "load_bundle",
    "ModelConfig",
    "ModelError",
    "MovementClassifier",
    "TrainConfig",
    "TrainError",
    "TrainingReport",
    "train",
]
