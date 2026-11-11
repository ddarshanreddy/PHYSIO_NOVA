"""Module F — evaluation.

Metrics and provenance for a model that, deliberately, **has not been trained
yet**. Two consequences shape this module:

* Everything here measures the *system around* the pose model — request
  latency, verdict agreement against human labels, and reproducible fingerprints
  of whichever bundle is deployed. No metric implies the thresholds are
  clinically correct; that is a separate, human decision recorded by
  ``thresholdsValidated``.
* Nothing is fabricated when labels are absent. Accuracy computed on an empty
  or unlabelled set returns ``None``, never 0 %.
"""

from __future__ import annotations

import hashlib
import json
import statistics
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence

__all__ = [
    "LatencySummary",
    "summarize_latencies",
    "LabelEvaluation",
    "evaluate_labels",
    "sha256_file",
    "ModelFingerprint",
    "fingerprint_model",
    "ModelRegistry",
]


# --- latency -------------------------------------------------------------------


@dataclass
class LatencySummary:
    count: int
    mean_ms: float
    p50_ms: float
    p95_ms: float
    max_ms: float

    def as_dict(self) -> Dict[str, Any]:
        return asdict(self)


def summarize_latencies(values: Sequence[float]) -> LatencySummary:
    """Summary of per-request processing times in milliseconds.

    ``p95`` uses the nearest-rank method on the sorted samples, which is the
    conservative choice for small sample sizes (it never interpolates below an
    observed value).
    """
    samples = [float(v) for v in values if v is not None]
    if not samples:
        return LatencySummary(0, 0.0, 0.0, 0.0, 0.0)
    ordered = sorted(samples)
    return LatencySummary(
        count=len(ordered),
        mean_ms=round(statistics.fmean(ordered), 3),
        p50_ms=round(_percentile(ordered, 0.50), 3),
        p95_ms=round(_percentile(ordered, 0.95), 3),
        max_ms=round(ordered[-1], 3),
    )


def _percentile(ordered: Sequence[float], q: float) -> float:
    if not ordered:
        return 0.0
    rank = max(1, int(round(q * len(ordered))))
    return float(ordered[min(rank, len(ordered)) - 1])


# --- label agreement -----------------------------------------------------------


@dataclass
class LabelEvaluation:
    labels: List[str]
    matrix: List[List[int]]
    accuracy: Optional[float]
    macro_f1: Optional[float]
    per_label: Dict[str, Dict[str, float]]
    report: str
    sample_count: int

    def as_dict(self) -> Dict[str, Any]:
        return asdict(self)


def evaluate_labels(
    y_true: Sequence[str],
    y_pred: Sequence[str],
    labels: Optional[Sequence[str]] = None,
) -> LabelEvaluation:
    """Confusion matrix + per-label metrics for verdict agreement.

    Compares engine verdicts against a human reviewer's labels (e.g. a
    physiotherapist's assessment of the same frames). Returns an explicitly
    empty result — ``accuracy=None`` — when there is nothing to compare, rather
    than reporting a confident-looking 0.

    Requires scikit-learn; the import is local so the API never needs it.
    """
    truth = list(y_true)
    predicted = list(y_pred)
    if len(truth) != len(predicted):
        raise ValueError(
            f"label arrays differ in length: {len(truth)} vs {len(predicted)}"
        )
    if not truth:
        return LabelEvaluation(
            labels=[], matrix=[], accuracy=None, macro_f1=None,
            per_label={}, report="", sample_count=0,
        )

    import numpy as np
    from sklearn.metrics import classification_report, confusion_matrix, f1_score

    if labels is None:
        labels = sorted(set(truth) | set(predicted))
    label_list = list(labels)

    matrix = confusion_matrix(truth, predicted, labels=label_list)
    correct = int(sum(matrix[i][i] for i in range(len(label_list))))
    accuracy = round(100.0 * correct / len(truth), 2)
    macro = round(
        float(f1_score(truth, predicted, labels=label_list, average="macro", zero_division=0)),
        4,
    )
    report = classification_report(
        truth, predicted, labels=label_list, zero_division=0, digits=3
    )

    per_label: Dict[str, Dict[str, float]] = {}
    for index, name in enumerate(label_list):
        tp = int(matrix[index][index])
        fp = int(sum(matrix[r][index] for r in range(len(label_list))) - tp)
        fn = int(sum(matrix[index]) - tp)
        support = int(sum(matrix[index]))
        precision = tp / (tp + fp) if (tp + fp) else 0.0
        recall = tp / (tp + fn) if (tp + fn) else 0.0
        per_label[name] = {
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "support": float(support),
        }

    return LabelEvaluation(
        labels=label_list,
        matrix=matrix.tolist(),
        accuracy=accuracy,
        macro_f1=macro,
        per_label=per_label,
        report=report,
        sample_count=len(truth),
    )


# --- model provenance ----------------------------------------------------------


def sha256_file(path: Path, chunk_size: int = 1 << 20) -> str:
    """Streaming SHA-256 of a model bundle (these files run to tens of MB)."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        while True:
            chunk = handle.read(chunk_size)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


@dataclass
class ModelFingerprint:
    path: str
    sha256: str
    size_bytes: int
    variant: str
    model_version: str
    pose_library: str = ""

    def as_dict(self) -> Dict[str, Any]:
        return asdict(self)


def fingerprint_model(
    path: Path, variant: str, model_version: str, pose_library: str = ""
) -> ModelFingerprint:
    """Reproducible identity of whatever pose bundle is actually deployed.

    Without this, "we evaluated model X" is unverifiable — the file on disk
    could have been replaced by any other ``.task`` bundle.
    """
    resolved = Path(path)
    if not resolved.exists():
        raise FileNotFoundError(f"Model bundle not found: {resolved}")
    return ModelFingerprint(
        path=str(resolved),
        sha256=sha256_file(resolved),
        size_bytes=resolved.stat().st_size,
        variant=variant,
        model_version=model_version,
        pose_library=pose_library,
    )


class ModelRegistry:
    """Append-only JSON sidecar recording which model produced which results.

    Lives next to the model bundles (``models/registry.json``) and is meant to
    be committed, unlike the bundles themselves — the hash is the evidence, the
    file is not.
    """

    def __init__(self, path: Path) -> None:
        self.path = Path(path)

    def load(self) -> Dict[str, Any]:
        if not self.path.exists():
            return {"entries": []}
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {"entries": []}
        return data if isinstance(data, dict) and isinstance(data.get("entries"), list) else {"entries": []}

    def record(
        self,
        fingerprint: ModelFingerprint,
        notes: str = "",
        validated_thresholds: bool = False,
    ) -> Dict[str, Any]:
        """Add an entry unless the same hash is already recorded.

        Re-recording an identical bundle would just churn the file; the hash is
        the identity, so it is the deduplication key.
        """
        data = self.load()
        entries: List[Dict[str, Any]] = data["entries"]
        if any(entry.get("sha256") == fingerprint.sha256 for entry in entries):
            return data
        import datetime as _dt

        entries.append(
            {
                **fingerprint.as_dict(),
                "notes": notes,
                "thresholdsValidated": validated_thresholds,
                "recordedAt": _dt.datetime.now(_dt.timezone.utc).isoformat(),
            }
        )
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        return data
