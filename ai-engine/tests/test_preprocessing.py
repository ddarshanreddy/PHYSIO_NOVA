"""Preprocessing pipeline tests.

Runs on a **synthetic fixture dataset** that is generated once per session and
clearly labelled non-clinical. Nothing here asserts clinical accuracy — the
suite verifies structure, determinism, leakage-freedom and honest reporting.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from preprocessing.augment import AugmentConfig, augment_sequence
from preprocessing.features import FeatureSpace, vector_from_sequence
from preprocessing.manifest import ClipRecord, DatasetManifest, ManifestError
from preprocessing.normalize import Normalizer, mirror_landmarks
from preprocessing.pipeline import PipelineConfig, PipelineError, run_pipeline
from preprocessing.sequence import SequenceData, SequenceError, load_sequence, write_sequence
from preprocessing.split import SplitConfig, SplitError, split_manifest
from preprocessing.synthetic import make_synthetic_dataset
from preprocessing.validate import validate_dataset
from schemas.landmarks import POSE_LANDMARK_NAMES, landmark_index

# Shared session fixtures (fixture_root / fixture_manifest / processed) live in
# conftest.py so the training suite runs against the same material.
LABELS = ["chin_tucks", "wall_angels", "pelvic_tilts", "ankle_alphabet"]


def _sequence(frames: int = 12, offset: float = 0.0) -> SequenceData:
    rng = np.random.default_rng(5)
    landmarks = rng.normal(0.5, 0.05, size=(frames, 33, 3)).astype(np.float32)
    landmarks[..., 0] += offset
    visibility = np.full((frames, 33), 0.9, dtype=np.float32)
    return SequenceData(landmarks=landmarks, visibility=visibility, fps=30.0)


# --- manifest -----------------------------------------------------------------


def test_manifest_round_trip(tmp_path):
    manifest = DatasetManifest(dataset_name="demo", root=tmp_path)
    manifest.clips.append(
        ClipRecord(
            clip_id="c1",
            subject_id="s1",
            exercise_key="chin_tucks",
            sequence_path="sequences/c1.npz",
            frame_count=10,
            fps=30.0,
        )
    )
    path = manifest.save(tmp_path / "manifest.json")
    loaded = DatasetManifest.load(path)

    assert len(loaded) == 1
    assert loaded.clips[0].clip_id == "c1"
    assert loaded.clips[0].label == "chin_tucks"
    assert loaded.clips[0].has_sequence
    assert loaded.labels() == ["chin_tucks"]
    assert loaded.subjects() == ["s1"]
    assert loaded.resolve_sequence(loaded.clips[0]) == tmp_path / "sequences/c1.npz"


def test_manifest_rejects_bad_schema(tmp_path):
    (tmp_path / "manifest.json").write_text('{"schemaVersion": 99, "clips": []}')
    with pytest.raises(ManifestError, match="schemaVersion"):
        DatasetManifest.load(tmp_path / "manifest.json")

    (tmp_path / "manifest.json").write_text('{"schemaVersion": 1, "clips": [{}]}')
    with pytest.raises(ManifestError, match="missing required field"):
        DatasetManifest.load(tmp_path / "manifest.json")


def test_manifest_rejects_unknown_split(tmp_path):
    raw = (
        '{"schemaVersion": 1, "clips": [{"clipId": "a", "subjectId": "s", '
        '"exerciseKey": "chin_tucks", "split": "holdout"}]}'
    )
    (tmp_path / "manifest.json").write_text(raw)
    with pytest.raises(ManifestError, match="invalid split"):
        DatasetManifest.load(tmp_path / "manifest.json")


# --- sequences ----------------------------------------------------------------


def test_sequence_write_and_load(tmp_path):
    data = _sequence()
    path = write_sequence(tmp_path / "s.npz", data)
    loaded = load_sequence(path)

    assert loaded.landmarks.shape == (12, 33, 3)
    assert loaded.visibility.shape == (12, 33)
    assert loaded.fps == pytest.approx(30.0)
    np.testing.assert_allclose(loaded.landmarks, data.landmarks, rtol=1e-6)


def test_sequence_rejects_corrupt_file(tmp_path):
    path = tmp_path / "bad.npz"
    path.write_bytes(b"not an npz file")
    with pytest.raises(SequenceError):
        load_sequence(path)


def test_sequence_rejects_wrong_shape(tmp_path):
    bad = SequenceData(
        landmarks=np.zeros((5, 12, 3), dtype=np.float32),
        visibility=np.zeros((5, 12), dtype=np.float32),
    )
    with pytest.raises(SequenceError, match="33 landmarks"):
        write_sequence(tmp_path / "bad2.npz", bad)


def test_sequence_rejects_empty(tmp_path):
    empty = SequenceData(
        landmarks=np.zeros((0, 33, 3), dtype=np.float32),
        visibility=np.zeros((0, 33), dtype=np.float32),
    )
    with pytest.raises(SequenceError, match="zero frames"):
        write_sequence(tmp_path / "empty.npz", empty)


# --- validation ---------------------------------------------------------------


def test_validation_passes_on_fixture(fixture_manifest):
    report = validate_dataset(fixture_manifest, catalog_keys=LABELS, require_sequence=True)
    assert report.ok, [f.as_dict() for f in report.errors]
    assert report.clip_count == 32
    assert report.subject_count == 8
    assert report.labels == sorted(LABELS)


def test_validation_flags_unknown_label(fixture_manifest):
    broken = fixture_manifest.with_clips(
        [
            ClipRecord(clip_id="x", subject_id="s", exercise_key="backflip")
            for _ in range(1)
        ]
    )
    report = validate_dataset(broken, catalog_keys=LABELS)
    assert not report.ok
    assert report.has("unknown_label")
    assert report.has("no_clips") is False


def test_validation_flags_missing_everything(tmp_path):
    manifest = DatasetManifest(dataset_name="d", root=tmp_path)
    manifest.clips.append(
        ClipRecord(clip_id="c", subject_id="s", exercise_key="chin_tucks")
    )
    report = validate_dataset(manifest, catalog_keys=LABELS)
    assert not report.ok
    assert report.has("missing_media_and_sequence")


def test_validation_flags_duplicate_clip_id(fixture_manifest):
    duplicated = fixture_manifest.with_clips(
        list(fixture_manifest.clips) + [fixture_manifest.clips[0]]
    )
    report = validate_dataset(duplicated, catalog_keys=LABELS)
    assert not report.ok
    assert report.has("duplicate_clip_id")


def test_validation_flags_frame_count_mismatch(fixture_manifest, tmp_path):
    # Re-point one clip at a sequence of a different length.
    source = fixture_manifest.resolve_sequence(fixture_manifest.clips[0])
    other = tmp_path / "short.npz"
    write_sequence(other, _sequence(frames=3))
    clip = ClipRecord(
        clip_id=fixture_manifest.clips[0].clip_id,
        subject_id=fixture_manifest.clips[0].subject_id,
        exercise_key=fixture_manifest.clips[0].exercise_key,
        sequence_path=str(other),
        frame_count=99,
    )
    broken = fixture_manifest.with_clips([clip])
    report = validate_dataset(broken, catalog_keys=LABELS, check_sequence_content=True)
    assert report.has("frame_count_mismatch")
    assert not report.ok


# --- normalization ------------------------------------------------------------


def test_mirror_swaps_left_and_right():
    landmarks = np.zeros((1, 33, 3), dtype=np.float32)
    left_shoulder = landmark_index("left_shoulder")
    right_shoulder = landmark_index("right_shoulder")
    landmarks[0, left_shoulder] = (0.7, 0.3, 0.05)
    landmarks[0, right_shoulder] = (0.3, 0.3, -0.05)

    mirrored = mirror_landmarks(landmarks)

    assert mirrored[0, left_shoulder, 0] == pytest.approx(-0.3)   # was right
    assert mirrored[0, left_shoulder, 2] == pytest.approx(-0.05)  # z preserved
    assert mirrored[0, right_shoulder, 0] == pytest.approx(-0.7)  # was left


def test_mirror_is_its_own_inverse():
    rng = np.random.default_rng(1)
    landmarks = rng.normal(size=(4, 33, 3)).astype(np.float32)
    np.testing.assert_allclose(mirror_landmarks(mirror_landmarks(landmarks)), landmarks)


def test_torso_normalization_is_scale_and_translation_invariant():
    base = _sequence(frames=6)
    scaled = base.copy()
    scaled.landmarks = base.landmarks * 3.0 + np.array([10.0, -4.0, 0.0], dtype=np.float32)

    normalizer = Normalizer(mode="torso")
    a = normalizer.apply(base)
    b = normalizer.apply(scaled)

    # Translation removed exactly; scale removed up to the reference-frame noise
    # introduced by per-sequence visibility gating.
    np.testing.assert_allclose(b.landmarks, a.landmarks, atol=0.05)
    assert a.meta["normalization"] == "torso"


def test_image_mode_is_a_passthrough():
    base = _sequence(frames=4)
    out = Normalizer(mode="image").apply(base)
    np.testing.assert_array_equal(out.landmarks, base.landmarks)


def test_normalizer_rejects_unknown_mode():
    with pytest.raises(ValueError, match="unknown normalization mode"):
        Normalizer(mode="banana")


# --- splitting ----------------------------------------------------------------


def test_split_is_deterministic(fixture_manifest):
    config = SplitConfig(seed=123)
    first, first_summary = split_manifest(fixture_manifest, config)
    second, second_summary = split_manifest(fixture_manifest, config)

    assert [c.split for c in first.clips] == [c.split for c in second.clips]
    assert first_summary.as_dict() == second_summary.as_dict()


def test_split_never_leaks_a_subject(fixture_manifest):
    _, summary = split_manifest(fixture_manifest, SplitConfig(seed=7))

    assert summary.leaked_subjects == []
    assert summary.group_count == 8
    assert set(summary.counts) == {"train", "val", "test"}
    assert all(count > 0 for count in summary.counts.values())


def test_split_puts_every_label_in_every_split(fixture_manifest):
    manifest, _ = split_manifest(fixture_manifest, SplitConfig(seed=7))
    for split in ("train", "val", "test"):
        assert sorted({c.exercise_key for c in manifest.by_split(split)}) == sorted(LABELS)


def test_split_respects_group_by_clip(fixture_manifest):
    _, summary = split_manifest(fixture_manifest, SplitConfig(group_by="clip", seed=7))
    assert summary.group_by == "clip"
    assert summary.group_count == len(fixture_manifest)


def test_split_warns_when_there_are_too_few_groups(fixture_manifest):
    tiny = fixture_manifest.with_clips(list(fixture_manifest.clips)[:2])
    _, summary = split_manifest(tiny, SplitConfig(seed=1))
    assert summary.empty_splits
    assert any("empty split" in w for w in summary.warnings)


def test_split_rejects_bad_ratios():
    with pytest.raises(SplitError, match="sum to 1.0"):
        SplitConfig(train=0.5, val=0.5, test=0.5)
    with pytest.raises(SplitError, match="train split must be"):
        SplitConfig(train=0.0, val=0.5, test=0.5)
    with pytest.raises(SplitError, match="group_by"):
        SplitConfig(group_by="camera")


# --- features -----------------------------------------------------------------


def test_feature_space_is_the_catalog_union():
    from exercises.registry import load_registry

    registry = load_registry()
    space = FeatureSpace.from_catalog(registry)

    assert space.angle_count >= 10
    assert space.landmark_count == 33
    assert len(space.names()) == space.dimension
    assert len(set(space.names())) == space.dimension, "feature names must be unique"

    # Every catalog angle key contributes a column.
    catalog_keys = {a.key for d in registry.all() for a in d.angles}
    assert catalog_keys <= {a.key for a in space.angles}


def test_ambiguous_catalog_key_gets_a_qualified_label():
    from exercises.registry import load_registry

    space = FeatureSpace.from_catalog(load_registry())
    conflicts = space.conflicts(load_registry())
    assert conflicts, "the catalog is expected to declare knee_extension twice"

    knee = [a for a in space.angles if a.key == "knee_extension"]
    assert len(knee) == 2
    assert all(a.feature_name != a.key for a in knee)
    assert len({a.feature_name for a in knee}) == 2


def test_feature_vector_missing_marks_unobservable_measurements():
    from exercises.registry import load_registry

    space = FeatureSpace.from_catalog(load_registry())
    data = _sequence(frames=10)

    # Blank out the left arm entirely: angles through those points must become
    # NaN with missing == 1.0 rather than a fabricated value.
    data.visibility[:, [landmark_index("left_elbow"), landmark_index("left_wrist")]] = 0.0

    vector = vector_from_sequence(data, space)
    names = space.names()
    index = {name: i for i, name in enumerate(names)}
    assert vector.shape == (space.dimension,)

    affected = [
        angle.feature_name
        for angle in space.angles
        if {"left_elbow", "left_wrist"} & set(angle.points)
    ]
    assert affected, "the catalog should declare angles through the left arm"

    for key in affected:
        mean_index = index[f"angle.{key}.mean"]
        missing_index = index[f"angle.{key}.missing"]
        assert np.isnan(vector[mean_index]), key
        assert vector[missing_index] == pytest.approx(1.0), key

    # Landmark columns for the blanked points carry no statistics at all.
    for name in ("left_elbow", "left_wrist"):
        assert np.isnan(vector[index[f"landmark.{name}.x_mean"]])


def test_feature_vector_is_deterministic():
    from exercises.registry import load_registry

    space = FeatureSpace.from_catalog(load_registry())
    data = _sequence(frames=8)
    first = vector_from_sequence(data, space)
    second = vector_from_sequence(data, space)
    np.testing.assert_array_equal(first, second)


def test_empty_sequence_yields_all_nan():
    from exercises.registry import load_registry

    space = FeatureSpace.from_catalog(load_registry())
    empty = SequenceData(
        landmarks=np.zeros((0, 33, 3), dtype=np.float32),
        visibility=np.zeros((0, 33), dtype=np.float32),
    )
    vector = vector_from_sequence(empty, space)
    assert vector.shape == (space.dimension,)
    assert np.isnan(vector).all()


def test_feature_space_round_trips_through_dict():
    from exercises.registry import load_registry

    space = FeatureSpace.from_catalog(load_registry())
    restored = FeatureSpace.from_dict(space.to_dict())
    assert restored.names() == space.names()
    assert restored.min_visibility == space.min_visibility


# --- augmentation -------------------------------------------------------------


def test_augmentation_is_deterministic_and_label_preserving():
    data = _sequence(frames=30)
    config = AugmentConfig(copies=4, seed=99)

    import random

    first = augment_sequence(data, "chin_tucks", config, random.Random(99))
    second = augment_sequence(data, "chin_tucks", config, random.Random(99))

    assert len(first) == 4
    assert all(v.frame_count == data.frame_count for v in first)
    assert all(v.meta.get("augmented") for v in first)
    for a, b in zip(first, second):
        np.testing.assert_array_equal(a.landmarks, b.landmarks)


def test_augmentation_can_be_disabled():
    data = _sequence()
    assert augment_sequence(data, "chin_tucks", AugmentConfig(copies=0)) == []
    assert augment_sequence(data, "chin_tucks", AugmentConfig(copies=0, mirror=True)) == []


def test_augmentation_respects_mirror_allow_list():
    data = _sequence(frames=30)
    config = AugmentConfig(copies=8, mirror=True, mirror_labels=("wall_angels",), seed=3)
    import random

    variants = augment_sequence(data, "chin_tucks", config, random.Random(3))
    assert all(v.meta.get("augmented") != "mirror" for v in variants)

    mirrored = augment_sequence(data, "wall_angels", config, random.Random(3))
    assert any(v.meta.get("augmented") == "mirror" for v in mirrored)


def test_augment_config_validation():
    with pytest.raises(ValueError, match="copies"):
        AugmentConfig(copies=-1)
    with pytest.raises(ValueError, match="jitter_fraction"):
        AugmentConfig(copies=1, jitter_fraction=1.5)


# --- pipeline -----------------------------------------------------------------


def test_pipeline_produces_a_complete_training_set(processed):
    assert processed.clip_count == 32
    assert processed.validation.ok
    assert processed.feature_path.exists()
    assert processed.report_path.exists()

    import json

    report = json.loads(processed.report_path.read_text(encoding="utf-8"))
    assert report["isFixtureData"] is True
    assert report["thresholdsValidated"] is False
    assert report["clinicalValidationStatus"] == "not_applicable_preclinical"
    assert report["split"]["leakedSubjects"] == []


def test_pipeline_features_are_well_formed(processed):
    import numpy as np

    with np.load(processed.feature_path, allow_pickle=False) as data:
        X = data["X"]
        labels = data["labels"]
        splits = data["splits"]
        subjects = data["subjects"]
        names = data["featureNames"]

    assert X.shape == (32, len(names))
    assert X.dtype == np.float32
    assert np.isfinite(X).all(), "synthetic data should produce finite features"
    assert sorted(set(labels)) == sorted(LABELS)
    assert set(splits) == {"train", "val", "test"}

    # The leakage invariant, checked independently of split.py.
    pairs = {}
    for subject, split in zip(subjects, splits):
        pairs.setdefault(str(subject), set()).add(str(split))
    assert all(len(v) == 1 for v in pairs.values())


def test_pipeline_refuses_an_invalid_dataset(fixture_root, tmp_path):
    broken_root = tmp_path / "broken"
    broken_root.mkdir()
    make_synthetic_dataset(broken_root, labels=LABELS, subjects=2, frames=5, seed=1)
    manifest = DatasetManifest.load(broken_root / "manifest.json")
    manifest.clips[0].exercise_key = "not_a_catalog_key"
    manifest.save(broken_root / "manifest.json")

    with pytest.raises(PipelineError, match="validation failed"):
        run_pipeline(PipelineConfig(root=broken_root))


def test_pipeline_requires_a_manifest(tmp_path):
    with pytest.raises(PipelineError, match="manifest not found"):
        run_pipeline(PipelineConfig(root=tmp_path))


def test_synthetic_dataset_is_labelled_as_fixture(fixture_manifest):
    assert fixture_manifest.dataset_name == "synthetic_fixture"
    assert all(clip.meta.get("synthetic") for clip in fixture_manifest.clips)
    assert fixture_manifest.source.startswith("preprocessing/synthetic.py")
