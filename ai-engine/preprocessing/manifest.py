"""Dataset manifest — the index that describes every clip in a dataset.

The manifest is deliberately a plain JSON document rather than a database: it
is the one artefact a human reviews before training, it can be diffed, and it
is small enough to commit (payloads themselves are not — see ``datasets/.gitignore``).

Paths are stored **relative to the manifest's own directory** so a dataset can
be moved or symlinked without rewriting anything.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence

SCHEMA_VERSION = 1
SPLIT_VALUES: Sequence[str] = ("train", "val", "test")

__all__ = [
    "SCHEMA_VERSION",
    "SPLIT_VALUES",
    "ManifestError",
    "ClipRecord",
    "DatasetManifest",
]


class ManifestError(ValueError):
    """Raised when a manifest cannot be parsed or violates its own schema."""


@dataclass
class ClipRecord:
    """One labelled clip: who moved, what they did, and where the data is."""

    clip_id: str
    subject_id: str
    exercise_key: str
    media_path: Optional[str] = None
    sequence_path: Optional[str] = None
    frame_count: int = 0
    fps: float = 0.0
    camera_position: str = ""
    sha256: str = ""
    annotation_path: Optional[str] = None
    split: Optional[str] = None
    meta: Dict = field(default_factory=dict)

    @property
    def label(self) -> str:
        """Class label. Alias of ``exercise_key`` kept explicit for readability."""
        return self.exercise_key

    @property
    def has_sequence(self) -> bool:
        return bool(self.sequence_path)

    @property
    def has_media(self) -> bool:
        return bool(self.media_path)

    def with_split(self, split: Optional[str]) -> "ClipRecord":
        if split is not None and split not in SPLIT_VALUES:
            raise ManifestError(f"invalid split {split!r}; expected one of {SPLIT_VALUES}")
        return replace(self, split=split)

    def resolve(self, relative: Optional[str], root: Path) -> Optional[Path]:
        if not relative:
            return None
        path = Path(relative)
        return path if path.is_absolute() else root / path

    def to_dict(self) -> Dict:
        return {
            "clipId": self.clip_id,
            "subjectId": self.subject_id,
            "exerciseKey": self.exercise_key,
            "mediaPath": self.media_path,
            "sequencePath": self.sequence_path,
            "frameCount": int(self.frame_count),
            "fps": float(self.fps),
            "cameraPosition": self.camera_position,
            "sha256": self.sha256,
            "annotationPath": self.annotation_path,
            "split": self.split,
            "meta": dict(self.meta),
        }

    @classmethod
    def from_dict(cls, raw: Dict) -> "ClipRecord":
        if not isinstance(raw, dict):
            raise ManifestError("each clip entry must be a JSON object")
        try:
            clip_id = str(raw["clipId"])
            subject_id = str(raw["subjectId"])
            exercise_key = str(raw["exerciseKey"])
        except KeyError as exc:
            raise ManifestError(f"clip entry missing required field {exc.args[0]!r}") from exc

        split = raw.get("split")
        if split is not None:
            split = str(split)
            if split not in SPLIT_VALUES:
                raise ManifestError(
                    f"clip {clip_id!r}: invalid split {split!r}; expected one of {SPLIT_VALUES}"
                )

        meta = raw.get("meta") or {}
        if not isinstance(meta, dict):
            raise ManifestError(f"clip {clip_id!r}: meta must be a JSON object")

        return cls(
            clip_id=clip_id,
            subject_id=subject_id,
            exercise_key=exercise_key,
            media_path=raw.get("mediaPath"),
            sequence_path=raw.get("sequencePath"),
            frame_count=int(raw.get("frameCount") or 0),
            fps=float(raw.get("fps") or 0.0),
            camera_position=str(raw.get("cameraPosition") or ""),
            sha256=str(raw.get("sha256") or ""),
            annotation_path=raw.get("annotationPath"),
            split=split,
            meta=meta,
        )


@dataclass
class DatasetManifest:
    """A validated collection of clips plus its provenance."""

    dataset_name: str
    root: Path
    clips: List[ClipRecord] = field(default_factory=list)
    source: str = ""
    schema_version: int = SCHEMA_VERSION
    path: Optional[Path] = None

    # -- io -----------------------------------------------------------------

    @classmethod
    def load(cls, path: Path) -> "DatasetManifest":
        path = Path(path)
        if not path.exists():
            raise ManifestError(f"manifest not found: {path}")
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise ManifestError(f"manifest {path} is not readable JSON: {exc}") from exc
        if not isinstance(raw, dict):
            raise ManifestError(f"manifest {path}: top level must be a JSON object")

        version = int(raw.get("schemaVersion") or 0)
        if version != SCHEMA_VERSION:
            raise ManifestError(
                f"manifest {path}: schemaVersion {version} is not supported "
                f"(expected {SCHEMA_VERSION})"
            )

        raw_clips = raw.get("clips")
        if not isinstance(raw_clips, list):
            raise ManifestError(f"manifest {path}: 'clips' must be a JSON array")

        clips = [ClipRecord.from_dict(entry) for entry in raw_clips]
        return cls(
            dataset_name=str(raw.get("datasetName") or path.parent.name),
            root=path.parent,
            clips=clips,
            source=str(raw.get("source") or ""),
            schema_version=version,
            path=path,
        )

    def save(self, path: Optional[Path] = None) -> Path:
        target = Path(path or self.path or (self.root / "manifest.json"))
        payload = {
            "schemaVersion": self.schema_version,
            "datasetName": self.dataset_name,
            "source": self.source,
            "root": ".",
            "clips": [clip.to_dict() for clip in self.clips],
        }
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(payload, indent=2, sort_keys=False), encoding="utf-8")
        self.path = target
        return target

    # -- queries ------------------------------------------------------------

    def __len__(self) -> int:
        return len(self.clips)

    def __iter__(self):
        return iter(self.clips)

    def find(self, clip_id: str) -> Optional[ClipRecord]:
        return next((c for c in self.clips if c.clip_id == clip_id), None)

    def labels(self) -> List[str]:
        return sorted({clip.exercise_key for clip in self.clips})

    def subjects(self) -> List[str]:
        return sorted({clip.subject_id for clip in self.clips})

    def by_split(self, split: str) -> List[ClipRecord]:
        return [clip for clip in self.clips if clip.split == split]

    def by_label(self, label: str) -> List[ClipRecord]:
        return [clip for clip in self.clips if clip.exercise_key == label]

    def by_subject(self, subject_id: str) -> List[ClipRecord]:
        return [clip for clip in self.clips if clip.subject_id == subject_id]

    def unassigned(self) -> List[ClipRecord]:
        return [clip for clip in self.clips if clip.split is None]

    def with_clips(self, clips: Iterable[ClipRecord]) -> "DatasetManifest":
        """Return a copy carrying ``clips`` (used when splits are assigned)."""
        return DatasetManifest(
            dataset_name=self.dataset_name,
            root=self.root,
            clips=list(clips),
            source=self.source,
            schema_version=self.schema_version,
            path=self.path,
        )

    def resolve_sequence(self, clip: ClipRecord) -> Optional[Path]:
        return clip.resolve(clip.sequence_path, self.root)

    def resolve_media(self, clip: ClipRecord) -> Optional[Path]:
        return clip.resolve(clip.media_path, self.root)
