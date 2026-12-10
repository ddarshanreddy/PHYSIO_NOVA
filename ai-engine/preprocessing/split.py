"""Leak-free train / val / test splitting.

Random splitting by clip is the classic way to produce a model that scores well
in the test set and fails on real patients: the same subject's body proportions,
clothing and camera setup land in both train and test, and the classifier learns
*who* rather than *what*. Everything here therefore groups by ``subjectId`` and
refuses to place one group in two splits.

Assignment is deterministic for a given seed and group ordering, so a run can be
reproduced and a test can assert on the exact partition.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from preprocessing.manifest import DatasetManifest, ClipRecord

__all__ = ["SplitConfig", "SplitSummary", "SplitError", "split_manifest"]


class SplitError(ValueError):
    """Raised for a configuration that cannot produce a usable split."""


@dataclass
class SplitConfig:
    train: float = 0.70
    val: float = 0.15
    test: float = 0.15
    seed: int = 42
    group_by: str = "subject"          # "subject" | "clip"
    #: Groups whose fill ratio is within this fraction of the best-filled split
    #: compete on label balance instead of size. Wider = more label balancing.
    balance_epsilon: float = 0.05

    def __post_init__(self) -> None:
        if self.group_by not in ("subject", "clip"):
            raise SplitError(f"group_by must be 'subject' or 'clip', got {self.group_by!r}")
        ratios = (self.train, self.val, self.test)
        if any(r < 0 for r in ratios):
            raise SplitError(f"split ratios must be non-negative, got {ratios}")
        if abs(sum(ratios) - 1.0) > 1e-6:
            raise SplitError(f"split ratios must sum to 1.0, got {sum(ratios):.6f}")
        if self.train <= 0:
            raise SplitError("the train split must be > 0 — an empty train set cannot learn")
        if self.balance_epsilon < 0:
            raise SplitError("balance_epsilon must be >= 0")

    @property
    def ratios(self) -> Dict[str, float]:
        return {"train": self.train, "val": self.val, "test": self.test}


@dataclass
class SplitSummary:
    counts: Dict[str, int] = field(default_factory=dict)
    label_counts: Dict[str, Dict[str, int]] = field(default_factory=dict)
    subject_counts: Dict[str, int] = field(default_factory=dict)
    achieved_ratios: Dict[str, float] = field(default_factory=dict)
    group_by: str = "subject"
    seed: int = 0
    group_count: int = 0
    warnings: List[str] = field(default_factory=list)
    #: subject id -> the splits its clips landed in. More than one entry means
    #: leakage; :meth:`split_manifest` raises before this can ever happen.
    subject_splits: Dict[str, List[str]] = field(default_factory=dict)

    @property
    def empty_splits(self) -> List[str]:
        return [name for name, count in self.counts.items() if count == 0]

    @property
    def labels_missing_from_train(self) -> List[str]:
        train = self.label_counts.get("train", {})
        return sorted(
            {
                label
                for split_labels in self.label_counts.values()
                for label in split_labels
                if label not in train
            }
        )

    @property
    def leaked_subjects(self) -> List[str]:
        """Subjects appearing in more than one split — must always be empty."""
        return sorted(
            subject
            for subject, splits in self.subject_splits.items()
            if len(set(splits)) > 1
        )

    def as_dict(self) -> Dict:
        return {
            "groupBy": self.group_by,
            "seed": self.seed,
            "groupCount": self.group_count,
            "counts": dict(self.counts),
            "achievedRatios": dict(self.achieved_ratios),
            "labelCounts": {k: dict(v) for k, v in self.label_counts.items()},
            "subjectCounts": dict(self.subject_counts),
            "leakedSubjects": self.leaked_subjects,
            "emptySplits": self.empty_splits,
            "labelsMissingFromTrain": self.labels_missing_from_train,
            "warnings": list(self.warnings),
        }


def _group_key(clip: ClipRecord, group_by: str) -> str:
    return clip.subject_id if group_by == "subject" else clip.clip_id


def split_manifest(
    manifest: DatasetManifest,
    config: Optional[SplitConfig] = None,
) -> Tuple[DatasetManifest, SplitSummary]:
    """Assign ``clip.split`` for every clip and return the updated manifest.

    Algorithm: groups are shuffled with ``config.seed`` then placed into the
    split that is furthest behind its target fill ratio; ties within
    ``balance_epsilon`` are broken by whichever choice least increases that
    split's per-label error, then by a fixed split order. The result is
    deterministic, size-accurate and label-balanced without ever splitting a
    subject across partitions.
    """
    config = config or SplitConfig()
    if not manifest.clips:
        raise SplitError("cannot split a manifest with no clips")

    groups: Dict[str, List[ClipRecord]] = {}
    for clip in manifest.clips:
        groups.setdefault(_group_key(clip, config.group_by), []).append(clip)

    group_ids = sorted(groups)
    random.Random(config.seed).shuffle(group_ids)

    # Bigger groups first: placing them early keeps the achieved sizes closest
    # to their targets, because a large group cannot be absorbed later.
    group_ids.sort(key=lambda gid: (-len(groups[gid]), gid))

    ratios = config.ratios
    total = len(manifest.clips)
    labels = manifest.labels()
    label_totals = {label: len(manifest.by_label(label)) for label in labels}
    target_size = {name: ratios[name] * total for name in ratios}
    target_label = {
        name: {label: ratios[name] * label_totals[label] for label in labels}
        for name in ratios
    }

    assigned: Dict[str, List[ClipRecord]] = {name: [] for name in ratios}
    assigned_counts: Dict[str, Dict[str, int]] = {
        name: {label: 0 for label in labels} for name in ratios
    }
    order = ("train", "val", "test")

    for gid in group_ids:
        group = groups[gid]
        group_labels: Dict[str, int] = {}
        for clip in group:
            group_labels[clip.exercise_key] = group_labels.get(clip.exercise_key, 0) + 1

        best_split = _choose_split(
            order=order,
            ratios=ratios,
            assigned_counts={k: len(v) for k, v in assigned.items()},
            label_counts=assigned_counts,
            group_labels=group_labels,
            target_size=target_size,
            target_label=target_label,
            total=total,
            epsilon=config.balance_epsilon,
        )
        assigned[best_split].extend(group)
        for label, count in group_labels.items():
            assigned_counts[best_split][label] += count

    clips: List[ClipRecord] = []
    for split in order:
        clips.extend(clip.with_split(split) for clip in assigned[split])
    # Preserve the original ordering so downstream indices stay stable.
    position = {clip.clip_id: index for index, clip in enumerate(manifest.clips)}
    clips.sort(key=lambda clip: position[clip.clip_id])

    summary = _summarize(clips, config, group_count=len(group_ids), labels=labels)
    return manifest.with_clips(clips), summary


def _choose_split(
    *,
    order: Sequence[str],
    ratios: Dict[str, float],
    assigned_counts: Dict[str, int],
    label_counts: Dict[str, Dict[str, int]],
    group_labels: Dict[str, int],
    target_size: Dict[str, float],
    target_label: Dict[str, Dict[str, float]],
    total: int,
    epsilon: float,
) -> str:
    # Fill ratio: 1.0 means untouched, 0.0 means at target, negative means over.
    fill = {
        name: (target_size[name] - assigned_counts[name]) / target_size[name]
        for name in order
        if target_size[name] > 0
    }
    if not fill:
        raise SplitError("no split has a non-zero target size")

    best_fill = max(fill.values())
    contenders = [name for name in order if fill.get(name, float("-inf")) >= best_fill - epsilon]
    if len(contenders) == 1:
        return contenders[0]

    def label_error(name: str) -> float:
        """Increase in summed absolute per-label error caused by this group."""
        error = 0.0
        for label, count in group_labels.items():
            before = abs(label_counts[name][label] - target_label[name][label])
            after = abs(label_counts[name][label] + count - target_label[name][label])
            error += after - before
        return error

    return min(contenders, key=lambda name: (label_error(name), order.index(name)))


def _summarize(
    clips: List[ClipRecord],
    config: SplitConfig,
    *,
    group_count: int,
    labels: Sequence[str],
) -> SplitSummary:
    summary = SplitSummary(
        group_by=config.group_by,
        seed=config.seed,
        group_count=group_count,
    )
    total = len(clips)
    subjects_per_split: Dict[str, set] = {name: set() for name in ("train", "val", "test")}

    for split in ("train", "val", "test"):
        members = [c for c in clips if c.split == split]
        summary.counts[split] = len(members)
        summary.achieved_ratios[split] = round(len(members) / total, 4) if total else 0.0
        summary.label_counts[split] = {
            label: sum(1 for c in members if c.exercise_key == label) for label in labels
        }
        for clip in members:
            subjects_per_split[split].add(clip.subject_id)
            summary.subject_splits.setdefault(clip.subject_id, []).append(split)
        summary.subject_counts[split] = len(subjects_per_split[split])

    if summary.empty_splits:
        summary.warnings.append(
            f"empty split(s): {', '.join(summary.empty_splits)} — not enough groups "
            f"({group_count}) for {config.group_by}-level splitting"
        )
    if summary.labels_missing_from_train:
        summary.warnings.append(
            f"label(s) absent from the train split: {summary.labels_missing_from_train}"
        )

    # The leakage guarantee is a property of subject-level grouping. With
    # group_by="clip" the caller has explicitly opted out of it (datasets with
    # one clip per subject), so the check must not fire there.
    if config.group_by == "subject":
        leaked = sorted(
            subject
            for subject in set().union(*subjects_per_split.values())
            if sum(subject in subjects_per_split[split] for split in subjects_per_split) > 1
        )
        if leaked:
            # Cannot happen through this code path; raised rather than warned so a
            # future refactor that breaks the guarantee fails loudly.
            raise SplitError(f"leakage detected — subject(s) in multiple splits: {leaked}")
    else:
        summary.warnings.append(
            "group_by='clip' does not guarantee subject-level isolation; "
            "use it only when each subject contributes a single clip"
        )

    for split in ("train", "val", "test"):
        deviation = abs(summary.achieved_ratios[split] - config.ratios[split])
        if deviation > 0.10:
            summary.warnings.append(
                f"{split} achieved {summary.achieved_ratios[split]:.1%} vs target "
                f"{config.ratios[split]:.1%}"
            )
    return summary
