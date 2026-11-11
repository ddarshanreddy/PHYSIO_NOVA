"""Evaluation layer — latency, label agreement and model provenance.

Metrics measure the *system*, never the clinical validity of the thresholds.
See ``evaluation/metrics.py`` for why every score is ``None`` rather than zero
when there is nothing to measure.
"""

from evaluation.metrics import (
    LabelEvaluation,
    LatencySummary,
    ModelFingerprint,
    ModelRegistry,
    evaluate_labels,
    fingerprint_model,
    sha256_file,
    summarize_latencies,
)

__all__ = [
    "LabelEvaluation",
    "LatencySummary",
    "ModelFingerprint",
    "ModelRegistry",
    "evaluate_labels",
    "fingerprint_model",
    "sha256_file",
    "summarize_latencies",
]
