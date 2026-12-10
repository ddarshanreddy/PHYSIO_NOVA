"""Dataset validation — every way a dataset can be silently wrong.

Validation never mutates data and never raises: it accumulates findings so a
single run reports *all* problems instead of stopping at the first. Callers
decide what to do with ``report.ok``; the pipeline refuses to train on errors
and records warnings in ``processed/report.json``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Set

from preprocessing.manifest import DatasetManifest
from preprocessing.sequence import SequenceError, load_sequence

__all__ = ["Finding", "ValidationReport", "validate_dataset"]


@dataclass
class Finding:
    code: str
    severity: str            # "error" | "warning"
    message: str
    clip_id: str = ""

    def as_dict(self) -> Dict:
        return {
            "code": self.code,
            "severity": self.severity,
            "clipId": self.clip_id,
            "message": self.message,
        }


@dataclass
class ValidationReport:
    findings: List[Finding] = field(default_factory=list)
    clip_count: int = 0
    subject_count: int = 0
    labels: List[str] = field(default_factory=list)

    def add(self, code: str, severity: str, message: str, clip_id: str = "") -> None:
        self.findings.append(
            Finding(code=code, severity=severity, message=message, clip_id=clip_id)
        )

    @property
    def errors(self) -> List[Finding]:
        return [f for f in self.findings if f.severity == "error"]

    @property
    def warnings(self) -> List[Finding]:
        return [f for f in self.findings if f.severity == "warning"]

    @property
    def ok(self) -> bool:
        """True when nothing that would corrupt training was found."""
        return not self.errors

    def codes(self) -> Set[str]:
        return {f.code for f in self.findings}

    def has(self, code: str) -> bool:
        return any(f.code == code for f in self.findings)

    def as_dict(self) -> Dict:
        return {
            "ok": self.ok,
            "clipCount": self.clip_count,
            "subjectCount": self.subject_count,
            "labels": list(self.labels),
            "errorCount": len(self.errors),
            "warningCount": len(self.warnings),
            "findings": [f.as_dict() for f in self.findings],
        }


def validate_dataset(
    manifest: DatasetManifest,
    *,
    catalog_keys: Optional[Iterable[str]] = None,
    require_sequence: bool = False,
    check_sequence_content: bool = True,
) -> ValidationReport:
    """Audit a manifest against the rules in ``datasets/README.md`` §3.

    Parameters
    ----------
    catalog_keys:
        Valid class labels. ``None`` skips the label check (used by manifest
        unit tests that do not want to load the whole catalog).
    require_sequence:
        Treat a clip with no extracted landmarks as an **error** rather than a
        warning. The training pipeline sets this after extraction.
    check_sequence_content:
        Open every ``.npz`` to catch corrupt/empty/mismatched files. Costs I/O;
        set False for a cheap structural pass.
    """
    report = ValidationReport(
        clip_count=len(manifest),
        subject_count=len(manifest.subjects()),
        labels=manifest.labels(),
    )

    if not manifest.clips:
        report.add("no_clips", "error", "manifest contains no clips")
        return report

    valid_labels = set(catalog_keys) if catalog_keys is not None else None
    seen_ids: Dict[str, int] = {}
    seen_hashes: Dict[str, str] = {}
    subject_labels: Dict[str, Set[str]] = {}

    for clip in manifest.clips:
        seen_ids[clip.clip_id] = seen_ids.get(clip.clip_id, 0) + 1
        subject_labels.setdefault(clip.subject_id, set()).add(clip.exercise_key)

        if clip.sha256:
            previous = seen_hashes.get(clip.sha256)
            if previous is None:
                seen_hashes[clip.sha256] = clip.clip_id
            elif previous != clip.clip_id:
                report.add(
                    "duplicate_content",
                    "warning",
                    f"identical sha256 to clip {previous!r} — likely a duplicated file",
                    clip.clip_id,
                )

        if valid_labels is not None and clip.exercise_key not in valid_labels:
            report.add(
                "unknown_label",
                "error",
                f"exerciseKey {clip.exercise_key!r} is not in the exercise catalog "
                f"(valid: {sorted(valid_labels)})",
                clip.clip_id,
            )

        media = manifest.resolve_media(clip)
        sequence = manifest.resolve_sequence(clip)

        if media is None and sequence is None:
            report.add(
                "missing_media_and_sequence",
                "error",
                "neither mediaPath nor sequencePath resolves to a file",
                clip.clip_id,
            )
            continue

        if sequence is None or not sequence.exists():
            if media is None or not media.exists():
                report.add(
                    "missing_media_and_sequence",
                    "error",
                    f"mediaPath {clip.media_path!r} does not exist and no sequence is extracted",
                    clip.clip_id,
                )
            elif require_sequence:
                report.add(
                    "missing_sequence",
                    "error",
                    "landmarks have not been extracted yet (run preprocessing.pipeline)",
                    clip.clip_id,
                )
            else:
                report.add(
                    "missing_sequence",
                    "warning",
                    "landmarks not extracted yet; media is present",
                    clip.clip_id,
                )
            continue

        if not check_sequence_content:
            continue

        try:
            data = load_sequence(sequence)
        except SequenceError as exc:
            report.add("corrupt_sequence", "error", str(exc), clip.clip_id)
            continue

        if data.is_empty:
            report.add("empty_sequence", "error", "sequence has zero frames", clip.clip_id)
            continue

        if clip.frame_count and clip.frame_count != data.frame_count:
            report.add(
                "frame_count_mismatch",
                "error",
                f"manifest says {clip.frame_count} frames, file has {data.frame_count}",
                clip.clip_id,
            )

    for clip_id, count in sorted(seen_ids.items()):
        if count > 1:
            report.add(
                "duplicate_clip_id",
                "error",
                f"clipId appears {count} times — clip ids must be unique",
                clip_id,
            )

    for subject, labels in sorted(subject_labels.items()):
        if len(labels) == 1 and len(manifest.by_subject(subject)) > 1:
            report.add(
                "unlabeled_subject",
                "warning",
                f"subject {subject!r} contributes {len(manifest.by_subject(subject))} clips "
                f"of a single class ({sorted(labels)[0]!r}); split balance will suffer",
            )

    return report
