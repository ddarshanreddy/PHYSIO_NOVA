"""Bundle export / import — the trained model plus everything needed to audit it.

A model file on its own is not evidence: nothing ties it to the data, the
configuration or the metrics that produced it. The bundle therefore carries
``model.joblib`` (the estimator) and ``bundle.json`` (label space, exact feature
vocabulary, model config, per-split metrics, dataset provenance and a SHA-256 of
the estimator). :func:`load_bundle` refuses to load a bundle whose recorded hash
does not match the file, so a swapped artefact cannot masquerade as the one that
was evaluated.

Nothing in a bundle claims clinical validity: ``isFixtureData`` and
``thresholdsValidated`` travel with it and are false by default.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

from evaluation.metrics import ModelRegistry, sha256_file
from training.model import ModelConfig, MovementClassifier

__all__ = [
    "BUNDLE_SCHEMA_VERSION",
    "BundleError",
    "BundleInfo",
    "export_bundle",
    "load_bundle",
    "find_bundle",
]

BUNDLE_SCHEMA_VERSION = 1
BUNDLE_FILENAME = "bundle.json"
ESTIMATOR_FILENAME = "model.joblib"
DEFAULT_BUNDLE_DIR = Path("models") / "movement_classifier"


class BundleError(RuntimeError):
    """Raised when a bundle is missing, malformed or fails its integrity check."""


@dataclass
class BundleInfo:
    path: Path
    model_version: str
    sha256: str
    label_space: List[str]
    feature_count: int
    metrics: Dict = field(default_factory=dict)
    is_fixture_data: bool = False
    thresholds_validated: bool = False

    def as_dict(self) -> Dict:
        payload = asdict(self)
        payload["path"] = str(self.path)
        return payload


def export_bundle(
    classifier: MovementClassifier,
    *,
    output_dir: Path,
    model_version: str,
    metrics: Optional[Dict] = None,
    training: Optional[Dict] = None,
    is_fixture_data: bool = False,
    notes: str = "",
    register: bool = True,
    extra: Optional[Dict] = None,
) -> BundleInfo:
    """Write ``model.joblib`` + ``bundle.json`` and (optionally) register the hash."""
    if not classifier.is_fitted:
        raise BundleError("cannot export an unfitted classifier")

    import joblib

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    estimator_path = output_dir / ESTIMATOR_FILENAME
    joblib.dump(classifier.estimator, estimator_path)

    digest = sha256_file(estimator_path)
    payload: Dict = {
        "schemaVersion": BUNDLE_SCHEMA_VERSION,
        "modelVersion": model_version,
        "createdAt": datetime.now(timezone.utc).isoformat(),
        "backend": "sklearn",
        "estimatorClass": type(classifier.estimator).__name__,
        "modelConfig": classifier.config.to_dict(),
        "labelSpace": list(classifier.label_space),
        "featureNames": list(classifier.feature_names),
        "featureSpace": dict(classifier.feature_space),
        "fit": classifier.diagnostics.as_dict(),
        "training": dict(training or {}),
        "metrics": dict(metrics or {}),
        "confidenceThreshold": float((extra or {}).get("confidenceThreshold", 0.0)),
        "sha256": digest,
        "estimatorFile": ESTIMATOR_FILENAME,
        # Honesty flags — travel with the model, never stripped.
        "isFixtureData": bool(is_fixture_data),
        "clinicalValidationStatus": "not_validated",
        "thresholdsValidated": False,
        "notes": notes,
    }
    if extra:
        payload["extra"] = dict(extra)

    bundle_path = output_dir / BUNDLE_FILENAME
    bundle_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    if register:
        from evaluation.metrics import fingerprint_model

        ModelRegistry(output_dir.parent / "registry.json").record(
            fingerprint_model(
                estimator_path,
                variant=classifier.config.kind,
                model_version=model_version,
            ),
            notes=notes or "movement classifier",
            validated_thresholds=False,
        )

    return BundleInfo(
        path=bundle_path,
        model_version=model_version,
        sha256=digest,
        label_space=list(classifier.label_space),
        feature_count=len(classifier.feature_names),
        metrics=dict(metrics or {}),
        is_fixture_data=bool(is_fixture_data),
        thresholds_validated=False,
    )


def find_bundle(root: Optional[Path] = None) -> Optional[Path]:
    """Locate ``bundle.json`` under ``root`` (default ``models/``), or None."""
    root = Path(root) if root else DEFAULT_BUNDLE_DIR
    if root.is_file() and root.name == BUNDLE_FILENAME:
        return root
    candidate = root / BUNDLE_FILENAME
    if candidate.exists():
        return candidate
    if root.exists():
        matches = sorted(root.rglob(BUNDLE_FILENAME))
        if matches:
            return matches[0]
    return None


def load_bundle(
    path: Optional[Path] = None,
    *,
    verify_hash: bool = True,
) -> MovementClassifier:
    """Rebuild a :class:`MovementClassifier` from a bundle directory or file.

    The estimator is loaded from ``model.joblib``; the label space, feature
    vocabulary and model configuration come from ``bundle.json``. Verifying the
    recorded SHA-256 first means a tampered or partially-written estimator is
    rejected rather than silently evaluated.
    """
    bundle_path = find_bundle(path) if path is None or Path(path).is_dir() else Path(path)
    if bundle_path is None or not bundle_path.exists():
        raise BundleError(f"no bundle found at {path or DEFAULT_BUNDLE_DIR}")

    try:
        payload = json.loads(bundle_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise BundleError(f"{bundle_path}: unreadable ({exc})") from exc

    version = int(payload.get("schemaVersion") or 0)
    if version != BUNDLE_SCHEMA_VERSION:
        raise BundleError(
            f"{bundle_path}: schemaVersion {version} unsupported "
            f"(expected {BUNDLE_SCHEMA_VERSION})"
        )

    estimator_path = bundle_path.parent / payload.get("estimatorFile", ESTIMATOR_FILENAME)
    if not estimator_path.exists():
        raise BundleError(f"estimator missing: {estimator_path}")

    if verify_hash:
        recorded = payload.get("sha256", "")
        actual = sha256_file(estimator_path)
        if recorded and recorded != actual:
            raise BundleError(
                f"{estimator_path}: SHA-256 mismatch (bundle says {recorded[:16]}…, "
                f"file is {actual[:16]}…) — the artefact is not the one that was evaluated"
            )

    import joblib

    classifier = MovementClassifier(
        ModelConfig.from_dict(payload.get("modelConfig") or {}),
        label_space=payload.get("labelSpace") or [],
        feature_names=payload.get("featureNames") or [],
        feature_space=payload.get("featureSpace") or {},
    )
    classifier._estimator = joblib.load(estimator_path)
    classifier._label_index = {
        label: index for index, label in enumerate(classifier.label_space)
    }
    fit = payload.get("fit") or {}
    classifier.diagnostics.n_samples = int(fit.get("n_samples", 0))
    classifier.diagnostics.n_features = int(fit.get("n_features", 0))
    classifier.diagnostics.classes_fitted = list(fit.get("classes_fitted", []))
    classifier.diagnostics.classes_missing_from_training = list(
        fit.get("classes_missing_from_training", [])
    )
    classifier.diagnostics.warnings = list(fit.get("warnings", []))
    classifier.bundle = payload  # type: ignore[attr-defined]
    return classifier
