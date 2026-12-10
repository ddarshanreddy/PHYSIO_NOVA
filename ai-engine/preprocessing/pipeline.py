"""End-to-end preprocessing: manifest → validate → normalize → features → split.

The pipeline is deliberately **all-or-nothing**: validation errors abort before
any artefact is written, so ``processed/`` never contains a half-built training
set that a later run might mistake for a complete one.

Outputs (all under ``<dataset>/processed/``):

``sequences/<clip_id>.npz``  normalized landmark sequences
``features.npz``             ``X`` plus label/split/subject columns and the feature vocabulary
``manifest.json``            the manifest with splits assigned and sequence paths repointed
``report.json``              validation + split summary + provenance + honesty flags
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Sequence

import numpy as np

from preprocessing.features import FeatureSpace, vector_from_sequence
from preprocessing.manifest import DatasetManifest, ManifestError
from preprocessing.normalize import Normalizer
from preprocessing.sequence import load_sequence, write_sequence
from preprocessing.split import SplitConfig, SplitError, SplitSummary, split_manifest
from preprocessing.validate import ValidationReport, validate_dataset

__all__ = [
    "PipelineError",
    "PipelineConfig",
    "PipelineResult",
    "run_pipeline",
    "main",
]


class PipelineError(RuntimeError):
    """Raised when the dataset cannot be preprocessed; message lists findings."""


@dataclass
class PipelineConfig:
    root: Path
    output_dir: Optional[Path] = None
    seed: int = 42
    split: SplitConfig = field(default_factory=SplitConfig)
    normalize_mode: str = "torso"
    min_visibility: float = 0.5
    check_sequence_content: bool = True
    #: Fail when a clip has media but no extracted landmarks. The training
    #: pipeline sets this so a run can never silently train on a subset.
    require_sequence: bool = True

    @property
    def resolved_output(self) -> Path:
        return Path(self.output_dir) if self.output_dir else Path(self.root) / "processed"


@dataclass
class PipelineResult:
    manifest: DatasetManifest
    validation: ValidationReport
    split_summary: SplitSummary
    feature_space: FeatureSpace
    feature_names: List[str]
    feature_path: Path
    report_path: Path
    clip_count: int = 0

    @property
    def labels(self) -> List[str]:
        return self.manifest.labels()

    def as_dict(self) -> Dict:
        return {
            "clipCount": self.clip_count,
            "labels": self.labels,
            "featureDimension": len(self.feature_names),
            "featurePath": str(self.feature_path),
            "reportPath": str(self.report_path),
        }


def run_pipeline(
    config: PipelineConfig,
    catalog_keys: Optional[Sequence[str]] = None,
) -> PipelineResult:
    """Execute the full preprocessing pass. Raises ``PipelineError`` on failure."""
    root = Path(config.root)
    manifest_path = root / "manifest.json"
    if not manifest_path.exists():
        raise PipelineError(f"manifest not found: {manifest_path}")

    manifest = DatasetManifest.load(manifest_path)
    from exercises.registry import load_registry

    registry = load_registry()
    if catalog_keys is None:
        catalog_keys = registry.keys()

    validation = validate_dataset(
        manifest,
        catalog_keys=catalog_keys,
        require_sequence=config.require_sequence,
        check_sequence_content=config.check_sequence_content,
    )
    # A key declared for different landmark triples is a catalog smell, not a
    # pipeline failure: FeatureSpace already gives each variant its own column.
    # Surface it so a human can clean the catalog up.
    space = FeatureSpace.from_catalog(registry, min_visibility=config.min_visibility)
    for message in space.conflicts(registry):
        validation.add("catalog_conflict", "warning", message)

    if not validation.ok:
        detail = "; ".join(f"{f.code}: {f.message}" for f in validation.errors[:10])
        raise PipelineError(f"dataset validation failed — {detail}")

    assigned, split_summary = split_manifest(manifest, config.split)

    normalizer = Normalizer(mode=config.normalize_mode, min_visibility=config.min_visibility)

    output = config.resolved_output
    sequences_dir = output / "sequences"
    sequences_dir.mkdir(parents=True, exist_ok=True)

    vectors: List[np.ndarray] = []
    clip_ids: List[str] = []
    labels: List[str] = []
    splits: List[str] = []
    subjects: List[str] = []

    for clip in assigned.clips:
        source = assigned.resolve_sequence(clip)
        if source is None or not source.exists():
            raise PipelineError(f"clip {clip.clip_id!r}: sequence missing at {source}")
        data = normalizer.apply(load_sequence(source))
        write_sequence(sequences_dir / f"{clip.clip_id}.npz", data)
        vectors.append(vector_from_sequence(data, space))
        clip_ids.append(clip.clip_id)
        labels.append(clip.exercise_key)
        splits.append(clip.split or "")
        subjects.append(clip.subject_id)

    matrix = np.stack(vectors).astype(np.float32) if vectors else np.zeros((0, space.dimension), np.float32)
    feature_path = output / "features.npz"
    np.savez_compressed(
        feature_path,
        X=matrix,
        clipIds=np.asarray(clip_ids),
        labels=np.asarray(labels),
        splits=np.asarray(splits),
        subjects=np.asarray(subjects),
        featureNames=np.asarray(space.names()),
        featureSpace=json.dumps(space.to_dict()),
    )

    # Repoint sequences at the normalized copies so a later run reads the same
    # representation the model was trained on. ``replace`` keeps the source
    # manifest's records untouched — it still points at the original media.
    processed_manifest = assigned.with_clips(
        [
            replace(clip, sequence_path=f"sequences/{clip.clip_id}.npz", media_path=None)
            for clip in assigned.clips
        ]
    )
    processed_manifest.save(output / "manifest.json")

    report = {
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "pipeline": {
            "normalizeMode": config.normalize_mode,
            "minVisibility": config.min_visibility,
            "seed": config.seed,
            "requireSequence": config.require_sequence,
        },
        "dataset": {
            "name": manifest.dataset_name,
            "source": manifest.source,
            "root": str(root),
            "clipCount": len(assigned),
        },
        "validation": validation.as_dict(),
        "split": split_summary.as_dict(),
        "features": {
            "dimension": space.dimension,
            "names": space.names(),
            "angleCount": space.angle_count,
            "distanceCount": space.distance_count,
        },
        # Honesty flags consumed by training/export and by anyone reading the report.
        "isFixtureData": _is_fixture(manifest),
        "clinicalValidationStatus": "not_applicable_preclinical",
        "thresholdsValidated": False,
    }
    report_path = output / "report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    return PipelineResult(
        manifest=assigned,
        validation=validation,
        split_summary=split_summary,
        feature_space=space,
        feature_names=space.names(),
        feature_path=feature_path,
        report_path=report_path,
        clip_count=len(assigned),
    )


def _is_fixture(manifest: DatasetManifest) -> bool:
    """Synthetic datasets are flagged so no downstream report can forget."""
    return manifest.dataset_name == "synthetic_fixture" or any(
        clip.meta.get("synthetic") for clip in manifest.clips
    )


def main(argv: Optional[Sequence[str]] = None) -> int:
    """``python -m preprocessing.pipeline --root datasets/fixtures``."""
    import argparse
    import sys

    parser = argparse.ArgumentParser(
        prog="python -m preprocessing.pipeline",
        description="Validate, normalize, featurize and split a dataset.",
    )
    parser.add_argument("--root", type=Path, required=True, help="directory holding manifest.json")
    parser.add_argument("--out", type=Path, default=None, help="output directory (default <root>/processed)")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--train", type=float, default=0.70)
    parser.add_argument("--val", type=float, default=0.15)
    parser.add_argument("--test", type=float, default=0.15)
    parser.add_argument("--group-by", choices=("subject", "clip"), default="subject")
    parser.add_argument("--normalize", choices=("torso", "image"), default="torso")
    parser.add_argument("--json", action="store_true", help="print the result as JSON")
    args = parser.parse_args(argv)

    config = PipelineConfig(
        root=args.root,
        output_dir=args.out,
        seed=args.seed,
        split=SplitConfig(
            train=args.train, val=args.val, test=args.test, seed=args.seed,
            group_by=args.group_by,
        ),
        normalize_mode=args.normalize,
    )

    try:
        result = run_pipeline(config)
    except (PipelineError, ManifestError, SplitError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    payload = {
        **result.as_dict(),
        "split": result.split_summary.as_dict(),
        "validationOk": result.validation.ok,
        "warnings": result.validation.warnings
        + result.split_summary.warnings,
    }
    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        print(
            f"clips={result.clip_count} features={len(result.feature_names)} "
            f"splits={result.split_summary.counts} "
            f"fixture={payload['isFixtureData']} "
            f"report={result.report_path}"
        )
        for warning in payload["warnings"]:
            print(f"  ! {warning}")
    return 0
