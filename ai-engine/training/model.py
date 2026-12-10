"""Movement classifier — the model that infers *which* exercise is being performed.

Architecture selection (Stage 5.5 of the roadmap)
-------------------------------------------------
The input is a fixed-length vector of pose-derived statistics (joint-angle
temporal summaries, scale-free landmark statistics, kinematics) — 346 columns
for the current catalog — not raw pixels. That shape argues for a tabular
classifier, not an image backbone:

* **``hist_gradient_boosting``** (default) — handles ``NaN`` natively, which
  matters because a missing landmark must stay "unobserved" rather than be
  imputed into a plausible-looking angle. Trains in milliseconds on CPU.
* **``random_forest``** — a second, structurally different baseline so a result
  that only one family of model can produce is not mistaken for a finding.

A sequence model (GRU/Transformer over the raw ``[T, 33, 3]`` landmark tensor)
is the documented upgrade path once a real dataset and torch are available; it
is deliberately **not** implemented here because nothing in this repository can
train or validate it. See ``requirements.txt``.

Why not image classification: there is no image dataset, MediaPipe already
converts pixels to a 33-point skeleton, and a CNN would learn camera framing
and clothing rather than movement.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Dict, List, Optional, Sequence

import numpy as np

__all__ = ["ModelConfig", "ModelError", "MovementClassifier"]

KINDS = ("hist_gradient_boosting", "random_forest")


class ModelError(RuntimeError):
    """Raised for configuration or data the estimator cannot accept."""


@dataclass
class ModelConfig:
    kind: str = "hist_gradient_boosting"
    seed: int = 42
    # --- histogram gradient boosting ---
    max_iter: int = 300
    learning_rate: float = 0.08
    min_samples_leaf: int = 5
    l2_regularization: float = 0.0
    early_stopping: bool = True
    n_iter_no_change: int = 20
    validation_fraction: float = 0.15
    # --- random forest ---
    n_estimators: int = 300
    max_depth: Optional[int] = None
    min_samples_split: int = 2

    def __post_init__(self) -> None:
        if self.kind not in KINDS:
            raise ModelError(f"kind must be one of {KINDS}, got {self.kind!r}")
        if self.seed < 0:
            raise ModelError("seed must be >= 0")
        if not 0 < self.learning_rate <= 1:
            raise ModelError("learning_rate must be in (0, 1]")
        if not 0 < self.validation_fraction < 1:
            raise ModelError("validation_fraction must be in (0, 1)")

    def to_dict(self) -> Dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, raw: Dict) -> "ModelConfig":
        known = {f for f in cls.__dataclass_fields__}
        return cls(**{k: v for k, v in raw.items() if k in known})


@dataclass
class FitDiagnostics:
    """What ``fit`` actually did — recorded so a report cannot omit it."""

    n_samples: int = 0
    n_features: int = 0
    classes_fitted: List[str] = field(default_factory=list)
    classes_missing_from_training: List[str] = field(default_factory=list)
    n_iterations: int = 0
    early_stopping_used: bool = False
    train_score_curve: List[float] = field(default_factory=list)
    val_score_curve: List[float] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    def as_dict(self) -> Dict:
        return asdict(self)


class MovementClassifier:
    """Fixed-label-space classifier over :class:`~preprocessing.features` vectors.

    ``label_space`` is fixed at construction to **every** catalog label, not to
    the subset that happens to appear in the training rows. That way
    :meth:`predict_proba` always returns the same column order for a given
    bundle, a class absent from training gets probability 0 rather than
    silently shifting the columns, and an inference-time argmax can never be
    misread as a different exercise.
    """

    def __init__(
        self,
        config: Optional[ModelConfig] = None,
        *,
        label_space: Optional[Sequence[str]] = None,
        feature_names: Optional[Sequence[str]] = None,
        feature_space: Optional[Dict] = None,
    ) -> None:
        self.config = config or ModelConfig()
        self.label_space: List[str] = sorted(label_space or [])
        self.feature_names: List[str] = list(feature_names or [])
        self.feature_space: Dict = dict(feature_space or {})
        self.diagnostics = FitDiagnostics()
        self._estimator = None
        self._label_index: Dict[str, int] = {}

    # -- state --------------------------------------------------------------

    @property
    def is_fitted(self) -> bool:
        return self._estimator is not None

    @property
    def classes_(self) -> List[str]:
        if self._estimator is None:
            raise ModelError("classifier has not been fitted")
        return [str(c) for c in self._estimator.classes_]

    @property
    def estimator(self):
        if self._estimator is None:
            raise ModelError("classifier has not been fitted")
        return self._estimator

    # -- construction -------------------------------------------------------

    def _build(self, n_samples: int, n_classes: int):
        import math

        from sklearn.ensemble import (
            HistGradientBoostingClassifier,
            RandomForestClassifier,
        )

        cfg = self.config
        if cfg.kind == "hist_gradient_boosting":
            # sklearn's internal early-stopping split happens *inside* our train
            # partition, so it never leaks validation or test subjects. It needs
            # a stratified holdout with at least one sample per class on each
            # side, which small datasets cannot provide — hence the explicit
            # size check rather than letting sklearn raise at fit time.
            holdout = math.ceil(cfg.validation_fraction * n_samples)
            use_es = (
                cfg.early_stopping
                and holdout >= n_classes
                and (n_samples - holdout) >= n_classes
            )
            return HistGradientBoostingClassifier(
                max_iter=cfg.max_iter,
                learning_rate=cfg.learning_rate,
                min_samples_leaf=cfg.min_samples_leaf,
                l2_regularization=cfg.l2_regularization,
                early_stopping=use_es,
                n_iter_no_change=cfg.n_iter_no_change,
                validation_fraction=cfg.validation_fraction if use_es else None,
                class_weight="balanced",
                random_state=cfg.seed,
            )
        return RandomForestClassifier(
            n_estimators=cfg.n_estimators,
            max_depth=cfg.max_depth,
            min_samples_split=cfg.min_samples_split,
            class_weight="balanced",
            random_state=cfg.seed,
            n_jobs=-1,
        )

    # -- training -----------------------------------------------------------

    def fit(self, X: np.ndarray, y: Sequence[str]) -> "MovementClassifier":
        if not self.label_space:
            raise ModelError("label_space must be set before fit")
        if not self.feature_names:
            raise ModelError("feature_names must be set before fit")

        X = np.asarray(X, dtype=np.float32)
        y = np.asarray(y).astype(str)
        if X.ndim != 2:
            raise ModelError(f"X must be 2-D, got {X.shape}")
        if X.shape[0] != y.shape[0]:
            raise ModelError(f"X has {X.shape[0]} rows but y has {y.shape[0]}")
        if X.shape[1] != len(self.feature_names):
            raise ModelError(
                f"X has {X.shape[1]} columns, feature_names lists {len(self.feature_names)}"
            )
        if X.shape[0] == 0:
            raise ModelError("cannot fit on an empty training set")

        unknown = sorted(set(y.tolist()) - set(self.label_space))
        if unknown:
            raise ModelError(
                f"training labels not in label_space: {unknown} "
                f"(label_space has {len(self.label_space)} entries)"
            )
        if len(set(y.tolist())) < 2:
            raise ModelError(
                f"training data contains a single class {sorted(set(y.tolist()))!r}; "
                "a classifier needs at least two"
            )
        if not np.isfinite(X[~np.isnan(X)]).all():
            raise ModelError("X contains inf or -inf (NaN is allowed, inf is not)")

        self._estimator = self._build(
            n_samples=X.shape[0], n_classes=len(set(y.tolist()))
        )
        self._estimator.fit(X, y)
        self._label_index = {
            label: index for index, label in enumerate(self.label_space)
        }

        fitted = [str(c) for c in self._estimator.classes_]
        # ``train_score_``/``validation_score_`` are numpy arrays when early
        # stopping ran and absent otherwise — never truth-test a numpy array.
        train_scores = getattr(self._estimator, "train_score_", None)
        val_scores = getattr(self._estimator, "validation_score_", None)
        self.diagnostics = FitDiagnostics(
            n_samples=int(X.shape[0]),
            n_features=int(X.shape[1]),
            classes_fitted=fitted,
            classes_missing_from_training=sorted(set(self.label_space) - set(fitted)),
            n_iterations=int(getattr(self._estimator, "n_iter_", 0) or 0),
            early_stopping_used=bool(
                getattr(self._estimator, "do_early_stopping_", False)
            ),
            train_score_curve=(
                [float(v) for v in np.asarray(train_scores).ravel()]
                if train_scores is not None
                else []
            ),
            val_score_curve=(
                [float(v) for v in np.asarray(val_scores).ravel()]
                if val_scores is not None
                else []
            ),
        )
        if self.diagnostics.classes_missing_from_training:
            self.diagnostics.warnings.append(
                "labels present in label_space but absent from training rows: "
                f"{self.diagnostics.classes_missing_from_training}"
            )
        if self.config.kind == "hist_gradient_boosting" and not (
            self.diagnostics.early_stopping_used
        ):
            if self.config.early_stopping:
                self.diagnostics.warnings.append(
                    f"early stopping not used: {X.shape[0]} training samples across "
                    f"{len(fitted)} classes is too few for a stratified holdout"
                )
            else:
                self.diagnostics.warnings.append(
                    "early stopping disabled by configuration"
                )
        return self

    # -- inference ----------------------------------------------------------

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """Probabilities aligned to ``label_space``, always ``[N, len(label_space)]``."""
        estimator = self.estimator
        X = np.asarray(X, dtype=np.float32)
        if X.ndim == 1:
            X = X.reshape(1, -1)
        if X.shape[1] != len(self.feature_names):
            raise ModelError(
                f"expected {len(self.feature_names)} features, got {X.shape[1]}"
            )
        raw = np.asarray(estimator.predict_proba(X), dtype=np.float64)
        out = np.zeros((X.shape[0], len(self.label_space)), dtype=np.float64)
        for column, cls in enumerate(estimator.classes_):
            index = self._label_index.get(str(cls))
            if index is not None:
                out[:, index] = raw[:, column]
        return out

    def predict(self, X: np.ndarray) -> np.ndarray:
        estimator = self.estimator
        X = np.asarray(X, dtype=np.float32)
        if X.ndim == 1:
            X = X.reshape(1, -1)
        return np.asarray(estimator.predict(X)).astype(str)

    def confidence(self, X: np.ndarray) -> np.ndarray:
        """Probability assigned to the predicted class."""
        probabilities = self.predict_proba(X)
        return probabilities.max(axis=1)

    def predict_with_confidence(self, X: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        labels = self.predict(X)
        probabilities = self.predict_proba(X)
        indices = np.array(
            [self._label_index.get(str(label), -1) for label in labels], dtype=int
        )
        scores = np.where(indices >= 0, probabilities[np.arange(len(labels)), np.maximum(indices, 0)], 0.0)
        return labels, scores

    def accept(self, labels: np.ndarray, scores: np.ndarray, threshold: float) -> np.ndarray:
        """Rejection mask: True where the prediction is confident enough to keep."""
        return np.asarray(scores, dtype=float) >= threshold
