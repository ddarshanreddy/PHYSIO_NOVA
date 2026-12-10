"""Training entry point: fit → evaluate → export, reproducibly.

    features.npz  ->  fit(train)  ->  score(train/val/test)  ->  bundle/

Everything is seeded, the split partition is read from the file rather than
re-derived (so preprocessing and training cannot disagree about who was in
which split), and a subject appearing in two splits aborts the run outright.

Optional augmentation is applied **only** to the training rows, by re-deriving
features from the stored normalized sequences — never to val/test, and never
written back to disk.
"""

from __future__ import annotations

import json
import random
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np

from preprocessing.augment import AugmentConfig, augment_sequence
from preprocessing.features import FeatureSpace, vector_from_sequence
from preprocessing.sequence import load_sequence
from training.dataset import FeatureMatrix
from training.evaluate import evaluate_dataset
from training.export import BundleInfo, export_bundle
from training.model import ModelConfig, MovementClassifier

__all__ = ["TrainError", "TrainConfig", "TrainingReport", "train", "tune_threshold"]


class TrainError(RuntimeError):
    """Raised when training cannot proceed; message states the reason."""


@dataclass
class TrainConfig:
    data_path: Path
    output_dir: Path = Path("models") / "movement_classifier"
    model: ModelConfig = field(default_factory=ModelConfig)
    model_version: str = "movement-classifier-0.1.0"
    seed: int = 42
    confidence_threshold: float = 0.0
    #: Search the validation split for a threshold trading coverage for
    #: selective accuracy. Off by default — see :func:`tune_threshold`.
    tune_threshold: bool = False
    min_coverage: float = 0.80
    threshold_candidates: int = 21
    augment: Optional[AugmentConfig] = None
    notes: str = ""
    skip_export: bool = False

    def __post_init__(self) -> None:
        self.data_path = Path(self.data_path)
        self.output_dir = Path(self.output_dir)
        if not 0.0 <= self.confidence_threshold <= 1.0:
            raise TrainError("confidence_threshold must be in [0, 1]")
        if not 0.0 < self.min_coverage <= 1.0:
            raise TrainError("min_coverage must be in (0, 1]")
        if self.threshold_candidates < 3:
            raise TrainError("threshold_candidates must be >= 3")
        if self.augment is not None and not isinstance(self.augment, AugmentConfig):
            raise TrainError(
                f"augment must be an AugmentConfig or None, got "
                f"{type(self.augment).__name__}"
            )


@dataclass
class TrainingReport:
    model_version: str
    generated_at: str
    data_path: str
    clip_count: int
    split_counts: Dict[str, int]
    feature_dimension: int
    label_space: List[str]
    model_config: Dict
    fit: Dict
    metrics: Dict[str, Dict]
    confidence_threshold: float
    threshold_tuned: bool
    is_fixture_data: bool
    clinical_validation_status: str = "not_validated"
    thresholds_validated: bool = False
    leakage: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    bundle: Dict = field(default_factory=dict)
    augmentation: Optional[Dict] = None

    def as_dict(self) -> Dict:
        return {
            "modelVersion": self.model_version,
            "generatedAt": self.generated_at,
            "dataPath": self.data_path,
            "clipCount": self.clip_count,
            "splitCounts": dict(self.split_counts),
            "featureDimension": self.feature_dimension,
            "labelSpace": list(self.label_space),
            "modelConfig": dict(self.model_config),
            "fit": dict(self.fit),
            "metrics": {k: dict(v) for k, v in self.metrics.items()},
            "confidenceThreshold": self.confidence_threshold,
            "thresholdTuned": self.threshold_tuned,
            "isFixtureData": self.is_fixture_data,
            "clinicalValidationStatus": self.clinical_validation_status,
            "thresholdsValidated": self.thresholds_validated,
            "leakage": list(self.leakage),
            "warnings": list(self.warnings),
            "augmentation": self.augmentation,
            "bundle": dict(self.bundle),
        }

    def save(self, path: Path) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.as_dict(), indent=2), encoding="utf-8")
        return path

    def summary(self) -> str:
        lines = [
            f"model        {self.model_version}  ({self.model_config.get('kind')})",
            f"clips        {self.clip_count}  splits={self.split_counts}",
            f"features     {self.feature_dimension}",
            f"fixture data {self.is_fixture_data}  "
            f"thresholdsValidated={self.thresholds_validated}",
            f"threshold    {self.confidence_threshold:.2f} (tuned={self.threshold_tuned})",
        ]
        for name, evaluation in self.metrics.items():
            lines.append(
                f"  {name:<6} n={evaluation['sample_count']:<4} "
                f"acc={evaluation['accuracy']}  macroF1={evaluation['macro_f1']}  "
                f"coverage={evaluation['coverage']}"
            )
        for warning in self.warnings:
            lines.append(f"  ! {warning}")
        return "\n".join(lines)


# --- threshold selection -------------------------------------------------------


def tune_threshold(
    predicted: np.ndarray,
    scores: np.ndarray,
    y_true: np.ndarray,
    *,
    min_coverage: float = 0.80,
    candidates: int = 21,
) -> float:
    """Pick the confidence cut-off with the best selective accuracy at
    ``min_coverage`` or better.

    Rejection only earns its place if accuracy on the kept predictions actually
    improves, so the objective is selective accuracy *subject to* a coverage
    floor — not raw accuracy, which is maximised by never rejecting anything.
    Ties resolve toward the lower threshold (more coverage). This is a heuristic
    over one validation split, **not** a clinical calibration; the chosen value
    is recorded in the bundle rather than hard-coded.
    """
    predicted = np.asarray(predicted).astype(str)
    scores = np.asarray(scores, dtype=float)
    y_true = np.asarray(y_true).astype(str)
    if y_true.size == 0:
        return 0.0

    best_threshold = 0.0
    best_key: Tuple[float, float] = (-1.0, -1.0)

    for threshold in np.linspace(0.0, 1.0, candidates):
        accepted = scores >= threshold
        coverage = float(accepted.mean())
        if coverage <= 0.0 or coverage < min_coverage:
            continue
        accuracy = float((predicted[accepted] == y_true[accepted]).mean())
        key = (accuracy, coverage)
        if key > best_key:
            best_key = key
            best_threshold = float(threshold)

    return best_threshold


# --- augmentation --------------------------------------------------------------


def _augment_training_rows(
    train: FeatureMatrix,
    config: TrainConfig,
    space: Optional[FeatureSpace],
) -> Tuple[np.ndarray, np.ndarray, Optional[Dict]]:
    """Return ``(X, y, info)`` for the training split with augmentation applied.

    Features are recomputed from ``processed/sequences/<clip_id>.npz`` because
    the stored matrix holds the *original* vectors; augmenting them in place
    would be meaningless. Returns the input unchanged when there is nothing to
    do, so the common path costs nothing.
    """
    if config.augment is None or not config.augment.enabled or space is None:
        return train.X, train.labels, None

    sequences_dir = Path(train.source).parent / "sequences"
    if not sequences_dir.exists():
        return train.X, train.labels, {
            "applied": 0,
            "note": f"no sequences directory at {sequences_dir}; augmentation skipped",
        }

    rng = random.Random(config.seed)
    extra_vectors: List[np.ndarray] = []
    extra_labels: List[str] = []
    skipped: List[str] = []

    for index in range(train.size):
        clip_id = str(train.clip_ids[index])
        path = sequences_dir / f"{clip_id}.npz"
        if not path.exists():
            skipped.append(clip_id)
            continue
        label = str(train.labels[index])
        try:
            data = load_sequence(path)
        except Exception:
            skipped.append(clip_id)
            continue
        for variant in augment_sequence(data, label, config.augment, rng):
            extra_vectors.append(vector_from_sequence(variant, space))
            extra_labels.append(label)

    info: Dict = {
        "applied": len(extra_vectors),
        "baseRows": int(train.size),
        "config": asdict(config.augment),
    }
    if skipped:
        info["skippedClips"] = skipped
    if not extra_vectors:
        info["note"] = "augmentation produced no variants"
        return train.X, train.labels, info

    X = np.concatenate(
        [train.X, np.stack(extra_vectors).astype(np.float32)], axis=0
    )
    y = np.concatenate([train.labels, np.asarray(extra_labels, dtype=str)])
    return X, y, info


# --- training ------------------------------------------------------------------


def train(config: TrainConfig) -> TrainingReport:
    """Run one complete fit → evaluate → export cycle."""
    matrix = FeatureMatrix.load(config.data_path)

    leakage = matrix.leakage_report
    if leakage:
        raise TrainError(
            f"subject leakage across splits: {leakage} — re-run preprocessing/split.py"
        )
    if "train" not in matrix.splits_present:
        raise TrainError(
            f"no training rows in {config.data_path} (splits present: "
            f"{matrix.splits_present})"
        )

    from exercises.registry import load_registry

    label_space = load_registry().keys()
    unknown = sorted(set(matrix.labels_present) - set(label_space))
    if unknown:
        raise TrainError(f"dataset labels not in the exercise catalog: {unknown}")

    space = (
        FeatureSpace.from_dict(matrix.feature_space) if matrix.feature_space else None
    )
    train_rows = matrix.subset("train")
    X_train, y_train, augmentation = _augment_training_rows(train_rows, config, space)

    classifier = MovementClassifier(
        config.model,
        label_space=label_space,
        feature_names=matrix.feature_names,
        feature_space=matrix.feature_space,
    )
    classifier.fit(X_train, y_train)

    threshold = config.confidence_threshold
    threshold_tuned = False
    if config.tune_threshold and "val" in matrix.splits_present:
        validation = matrix.subset("val")
        predicted, scores = classifier.predict_with_confidence(validation.X)
        threshold = tune_threshold(
            predicted,
            scores,
            validation.labels,
            min_coverage=config.min_coverage,
            candidates=config.threshold_candidates,
        )
        threshold_tuned = True

    metrics = {
        name: evaluation.as_dict()
        for name, evaluation in evaluate_dataset(
            classifier, matrix, threshold=threshold
        ).items()
    }

    warnings: List[str] = list(classifier.diagnostics.warnings)
    if matrix.is_fixture_data:
        warnings.append(
            "metrics come from synthetic fixture data — pipeline verification only, "
            "not a measure of clinical performance"
        )
    if not threshold_tuned and config.tune_threshold:
        warnings.append("threshold tuning requested but no validation split exists")
    for finding in (matrix.report.get("validation") or {}).get("findings", []):
        if finding.get("code") == "catalog_conflict":
            warnings.append(f"catalog: {finding.get('message')}")

    split_counts = {
        split: int((matrix.splits == split).sum())
        for split in sorted(matrix.splits_present)
    }
    training_info = {
        "seed": config.seed,
        "dataPath": str(config.data_path),
        "splitCounts": split_counts,
        "augmentation": augmentation,
        "note": config.notes,
    }

    bundle_info: Optional[BundleInfo] = None
    if not config.skip_export:
        bundle_info = export_bundle(
            classifier,
            output_dir=config.output_dir,
            model_version=config.model_version,
            metrics=metrics,
            training=training_info,
            is_fixture_data=matrix.is_fixture_data,
            notes=config.notes,
            extra={"confidenceThreshold": threshold},
        )

    report = TrainingReport(
        model_version=config.model_version,
        generated_at=datetime.now(timezone.utc).isoformat(),
        data_path=str(config.data_path),
        clip_count=matrix.size,
        split_counts=split_counts,
        feature_dimension=matrix.dimension,
        label_space=list(label_space),
        model_config=config.model.to_dict(),
        fit=classifier.diagnostics.as_dict(),
        metrics=metrics,
        confidence_threshold=round(float(threshold), 4),
        threshold_tuned=threshold_tuned,
        is_fixture_data=matrix.is_fixture_data,
        leakage=leakage,
        warnings=warnings,
        bundle=bundle_info.as_dict() if bundle_info else {},
        augmentation=augmentation,
    )

    if not config.skip_export:
        report.save(Path(config.output_dir) / "training_report.json")

    return report
