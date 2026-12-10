"""Optional motion classification for the engine (Stage 5.8).

``analysis.recognition`` answers *"which exercise did the caller declare?"* — an
identity mapping, deliberately not motion classification. This module is the
other half: it answers *"which exercise does the observed movement look like?"*
**when a trained bundle exists**, and returns ``None`` when one does not.

It is deliberately separate from the analysis pipeline:

* A missing bundle is a normal state, not an error — the engine ships without a
  trained model and must keep working.
* Nothing here changes ``AnalysisResult``. Wiring a motion classification into
  the response contract (where ``recognitionConfidence`` is currently always
  ``null``) is a Stage 6/7 decision because it changes a documented API field.
* Predictions carry ``accepted`` so a low-confidence guess can be discarded
  instead of being presented as a recognition.

Read-only after load: ``MovementClassifier.predict`` does not mutate state, so
one loaded bundle can be shared across request threads.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Optional

from core.config import Settings, get_settings
from core.logging import get_logger
from preprocessing.features import FeatureSpace, vector_from_sequence
from preprocessing.sequence import SequenceData

__all__ = [
    "ClassifierError",
    "MovementPrediction",
    "load_model",
    "classify_sequence",
    "clear_cache",
]

log = get_logger("classifier")


class ClassifierError(RuntimeError):
    """Raised when a configured bundle exists but cannot be loaded."""


@dataclass(frozen=True)
class MovementPrediction:
    label: str
    confidence: float
    accepted: bool
    model_version: str
    runner_up: Optional[str] = None
    runner_up_confidence: float = 0.0

    def as_dict(self) -> dict:
        return {
            "label": self.label,
            "confidence": round(self.confidence, 4),
            "accepted": self.accepted,
            "modelVersion": self.model_version,
            "runnerUp": self.runner_up,
            "runnerUpConfidence": round(self.runner_up_confidence, 4),
        }


def _resolve_path(path: Optional[Path], settings: Settings) -> Optional[Path]:
    if path is not None:
        return Path(path)
    configured = getattr(settings, "MODEL_BUNDLE_PATH", None)
    return Path(configured) if configured else None


@lru_cache(maxsize=4)
def _load_cached(resolved: str, verify_hash: bool):
    from training.export import load_bundle

    return load_bundle(Path(resolved), verify_hash=verify_hash)


def load_model(
    path: Optional[Path] = None,
    *,
    settings: Optional[Settings] = None,
    verify_hash: bool = True,
    required: bool = False,
):
    """Load a trained bundle, or return ``None`` when none is configured.

    ``required=True`` turns "no bundle" into ``ClassifierError``, for callers
    (tests, an explicit ``/classify`` route) that must not silently degrade.
    """
    settings = settings or get_settings()
    resolved = _resolve_path(path, settings)
    if resolved is None:
        if required:
            raise ClassifierError(
                "no movement classifier configured — set MODEL_BUNDLE_PATH "
                "or pass an explicit path"
            )
        return None

    resolved = Path(resolved)
    if resolved.is_dir():
        from training.export import find_bundle

        bundle = find_bundle(resolved)
        if bundle is None:
            if required:
                raise ClassifierError(f"no bundle.json under {resolved}")
            return None
        resolved = bundle

    if not resolved.exists():
        if required:
            raise ClassifierError(f"bundle not found: {resolved}")
        log.info("No movement classifier at %s — motion classification disabled", resolved)
        return None

    try:
        return _load_cached(str(resolved), verify_hash)
    except Exception as exc:  # bundle integrity, joblib, schema — all fatal here
        if required:
            raise ClassifierError(f"could not load bundle {resolved}: {exc}") from exc
        log.warning("Movement classifier at %s could not be loaded: %s", resolved, exc)
        return None


def classify_sequence(
    data: SequenceData,
    classifier=None,
    *,
    threshold: Optional[float] = None,
    settings: Optional[Settings] = None,
) -> Optional[MovementPrediction]:
    """Classify one landmark sequence, or return ``None`` when unavailable.

    ``threshold`` defaults to the value recorded in the bundle; below it the
    prediction is returned with ``accepted=False`` rather than dropped, so a
    caller can decide whether to surface it.
    """
    if classifier is None:
        classifier = load_model(settings=settings)
    if classifier is None or not classifier.is_fitted:
        return None

    space_raw = classifier.feature_space
    space = FeatureSpace.from_dict(space_raw) if space_raw else None
    if space is None:
        log.warning("Bundle has no feature space — cannot classify")
        return None

    vector = vector_from_sequence(data, space).reshape(1, -1)
    labels, scores = classifier.predict_with_confidence(vector)
    label = str(labels[0])
    confidence = float(scores[0])

    ordered = sorted(
        zip(classifier.label_space, classifier.predict_proba(vector)[0].tolist()),
        key=lambda item: item[1],
        reverse=True,
    )
    runner_up = next((name for name, _ in ordered if name != label), None)
    runner_up_confidence = float(
        next((value for name, value in ordered if name == runner_up), 0.0)
    )

    if threshold is None:
        threshold = float(
            (getattr(classifier, "bundle", {}) or {}).get("confidenceThreshold", 0.0)
        )

    return MovementPrediction(
        label=label,
        confidence=confidence,
        accepted=confidence >= threshold,
        model_version=str(
            (getattr(classifier, "bundle", {}) or {}).get("modelVersion", "unknown")
        ),
        runner_up=runner_up,
        runner_up_confidence=runner_up_confidence,
    )


def clear_cache() -> None:
    """Drop the loaded-bundle cache (used by tests that swap bundles)."""
    _load_cached.cache_clear()
