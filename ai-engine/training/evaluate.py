"""Validation metrics for a trained movement classifier.

Every number here answers a specific question and none of them is dressed up as
something it is not:

* ``accuracy`` / ``macro_f1`` / ``weighted_f1`` — plain agreement with the
  held-out labels. Computed with **no rejection**, so a low-confidence guess
  counts as a mistake rather than being quietly excluded.
* ``coverage`` + ``selective_accuracy`` — what happens once a confidence
  threshold is applied. Reported separately because accuracy on the accepted
  subset alone flatters a model that simply refuses hard cases.
* ``isFixtureData`` — propagated from the dataset report. Fixture metrics prove
  the pipeline runs; they say nothing about clinical performance.

When a split has no rows the result carries ``accuracy=None``, never 0 — the
same rule ``evaluation/metrics.py`` already follows.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Dict, List, Optional

import numpy as np

from evaluation.metrics import evaluate_labels
from training.dataset import FeatureMatrix
from training.model import MovementClassifier

__all__ = ["SplitEvaluation", "evaluate_split", "evaluate_dataset"]


@dataclass
class SplitEvaluation:
    split: str
    sample_count: int
    accuracy: Optional[float]
    macro_f1: Optional[float]
    weighted_f1: Optional[float]
    coverage: float
    rejected: int
    selective_accuracy: Optional[float]
    labels: List[str] = field(default_factory=list)
    matrix: List[List[int]] = field(default_factory=list)
    per_label: Dict[str, Dict[str, float]] = field(default_factory=dict)
    report: str = ""
    confidence_threshold: float = 0.0
    mean_confidence: Optional[float] = None
    is_fixture_data: bool = False

    def as_dict(self) -> Dict:
        return asdict(self)


def _weighted_f1(y_true: List[str], y_pred: List[str], labels: List[str]) -> Optional[float]:
    if not y_true:
        return None
    from sklearn.metrics import f1_score

    return round(
        float(
            f1_score(y_true, y_pred, labels=labels, average="weighted", zero_division=0)
        ),
        4,
    )


def evaluate_split(
    classifier: MovementClassifier,
    matrix: FeatureMatrix,
    split: str,
    *,
    threshold: float = 0.0,
) -> SplitEvaluation:
    """Score one split. ``threshold`` of 0 disables rejection entirely."""
    subset = matrix.subset(split)
    y_true = subset.labels.astype(str).tolist()
    labels = sorted(set(y_true))

    predicted, scores = classifier.predict_with_confidence(subset.X)
    accepted = classifier.accept(predicted, scores, threshold)

    # Conservative accuracy: a rejected prediction is a wrong prediction, so
    # raising the threshold can never inflate the headline number.
    correct = [
        bool(ok) and str(prediction) == truth
        for prediction, truth, ok in zip(predicted, y_true, accepted)
    ]
    accuracy = round(100.0 * sum(correct) / len(correct), 2) if correct else None

    evaluation = evaluate_labels(y_true, [str(p) for p in predicted], labels=labels)
    macro_f1 = evaluation.macro_f1
    weighted = _weighted_f1(y_true, [str(p) for p in predicted], labels)

    accepted_indices = np.nonzero(accepted)[0]
    rejected = int((~accepted).sum())
    if accepted_indices.size:
        accepted_correct = sum(
            1
            for i in accepted_indices
            if str(predicted[i]) == y_true[int(i)]
        )
        selective = round(100.0 * accepted_correct / accepted_indices.size, 2)
    else:
        selective = None

    return SplitEvaluation(
        split=split,
        sample_count=len(y_true),
        accuracy=accuracy,
        macro_f1=macro_f1,
        weighted_f1=weighted,
        coverage=round(float(accepted.mean()), 4) if accepted.size else 0.0,
        rejected=rejected,
        selective_accuracy=selective,
        labels=evaluation.labels,
        matrix=evaluation.matrix,
        per_label=evaluation.per_label,
        report=evaluation.report,
        confidence_threshold=threshold,
        mean_confidence=round(float(scores.mean()), 4) if scores.size else None,
        is_fixture_data=matrix.is_fixture_data,
    )


def evaluate_dataset(
    classifier: MovementClassifier,
    matrix: FeatureMatrix,
    *,
    threshold: float = 0.0,
    splits: Optional[List[str]] = None,
) -> Dict[str, SplitEvaluation]:
    """Score every requested split that actually has rows."""
    wanted = splits or ["train", "val", "test"]
    results: Dict[str, SplitEvaluation] = {}
    for split in wanted:
        if split in matrix.splits_present:
            results[split] = evaluate_split(
                classifier, matrix, split, threshold=threshold
            )
    return results
