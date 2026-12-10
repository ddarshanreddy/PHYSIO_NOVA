"""Loading of the preprocessed feature matrix produced by ``preprocessing``.

``features.npz`` is the contract between the two halves of Stage 5: preprocessing
never imports scikit-learn, training never re-derives features, and the file
itself records the exact feature vocabulary so a bundle can be checked against
the data it was fitted on.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence

import numpy as np

__all__ = ["DatasetError", "FeatureMatrix"]


class DatasetError(RuntimeError):
    """Raised when a feature matrix is missing, corrupt or inconsistent."""


@dataclass
class FeatureMatrix:
    """``X`` plus the metadata columns needed to split, audit and report on it."""

    X: np.ndarray
    labels: np.ndarray
    splits: np.ndarray
    subjects: np.ndarray
    clip_ids: np.ndarray
    feature_names: List[str]
    feature_space: Dict = field(default_factory=dict)
    source: str = ""
    is_fixture_data: bool = False
    report: Dict = field(default_factory=dict)

    # -- io -----------------------------------------------------------------

    @classmethod
    def load(cls, path: Path, report_path: Optional[Path] = None) -> "FeatureMatrix":
        path = Path(path)
        if not path.exists():
            raise DatasetError(f"feature matrix not found: {path}")
        try:
            with np.load(path, allow_pickle=False) as handle:
                required = {"X", "labels", "splits", "subjects", "clipIds", "featureNames"}
                missing = required - set(handle.files)
                if missing:
                    raise DatasetError(f"{path}: missing array(s) {sorted(missing)}")
                matrix = cls(
                    X=np.asarray(handle["X"], dtype=np.float32),
                    labels=np.asarray(handle["labels"]).astype(str),
                    splits=np.asarray(handle["splits"]).astype(str),
                    subjects=np.asarray(handle["subjects"]).astype(str),
                    clip_ids=np.asarray(handle["clipIds"]).astype(str),
                    feature_names=np.asarray(handle["featureNames"]).astype(str).tolist(),
                    feature_space=(
                        json.loads(str(handle["featureSpace"]))
                        if "featureSpace" in handle.files
                        else {}
                    ),
                    source=str(path),
                )
        except DatasetError:
            raise
        except (OSError, ValueError) as exc:
            raise DatasetError(f"{path}: could not be read ({exc})") from exc

        matrix._validate_shape()

        report = _read_report(report_path or path.parent / "report.json")
        matrix.report = report
        matrix.is_fixture_data = bool(report.get("isFixtureData", False))
        return matrix

    def _validate_shape(self) -> None:
        if self.X.ndim != 2:
            raise DatasetError(f"X must be 2-D [N, D], got shape {self.X.shape}")
        rows = self.X.shape[0]
        for name, column in (
            ("labels", self.labels),
            ("splits", self.splits),
            ("subjects", self.subjects),
            ("clipIds", self.clip_ids),
        ):
            if column.shape[0] != rows:
                raise DatasetError(
                    f"{name} has {column.shape[0]} entries but X has {rows} rows"
                )
        if self.X.shape[1] != len(self.feature_names):
            raise DatasetError(
                f"X has {self.X.shape[1]} columns but featureNames lists "
                f"{len(self.feature_names)}"
            )

    # -- queries ------------------------------------------------------------

    @property
    def size(self) -> int:
        return int(self.X.shape[0])

    @property
    def dimension(self) -> int:
        return int(self.X.shape[1])

    @property
    def labels_present(self) -> List[str]:
        return sorted(set(self.labels.tolist()))

    @property
    def splits_present(self) -> List[str]:
        return sorted(set(self.splits.tolist()))

    def subset(self, split: str) -> "FeatureMatrix":
        """Rows belonging to one split, metadata kept in step."""
        mask = self.splits == split
        if not mask.any():
            raise DatasetError(
                f"split {split!r} has no rows (available: {self.splits_present})"
            )
        return FeatureMatrix(
            X=self.X[mask],
            labels=self.labels[mask],
            splits=self.splits[mask],
            subjects=self.subjects[mask],
            clip_ids=self.clip_ids[mask],
            feature_names=list(self.feature_names),
            feature_space=dict(self.feature_space),
            source=self.source,
            is_fixture_data=self.is_fixture_data,
            report=dict(self.report),
        )

    def select(self, indices: Sequence[int]) -> "FeatureMatrix":
        idx = np.asarray(indices, dtype=int)
        return FeatureMatrix(
            X=self.X[idx],
            labels=self.labels[idx],
            splits=self.splits[idx],
            subjects=self.subjects[idx],
            clip_ids=self.clip_ids[idx],
            feature_names=list(self.feature_names),
            feature_space=dict(self.feature_space),
            source=self.source,
            is_fixture_data=self.is_fixture_data,
            report=dict(self.report),
        )

    @property
    def leakage_report(self) -> List[str]:
        """Subjects seen in more than one split — must be empty."""
        seen: Dict[str, set] = {}
        for subject, split in zip(self.subjects, self.splits):
            seen.setdefault(str(subject), set()).add(str(split))
        return sorted(s for s, splits in seen.items() if len(splits) > 1)


def _read_report(path: Path) -> Dict:
    path = Path(path)
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}
