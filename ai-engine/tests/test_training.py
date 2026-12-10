"""Training pipeline tests.

Everything runs on the shared synthetic fixture dataset from ``conftest.py``.
Assertions cover structure, determinism, leakage-freedom and the honesty flags
that must travel with any exported bundle — **not** clinical performance, which
fixture data cannot demonstrate.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from training.dataset import DatasetError, FeatureMatrix
from training.evaluate import SplitEvaluation, evaluate_dataset, evaluate_split
from training.export import BundleError, export_bundle, find_bundle, load_bundle
from training.model import ModelConfig, ModelError, MovementClassifier
from training.train import TrainConfig, TrainError, TrainingReport, train, tune_threshold

LABELS = ["chin_tucks", "wall_angels", "pelvic_tilts", "ankle_alphabet"]


@pytest.fixture(scope="session")
def matrix(processed) -> FeatureMatrix:
    return FeatureMatrix.load(processed.feature_path)


@pytest.fixture(scope="session")
def fitted(processed, matrix) -> MovementClassifier:
    from exercises.registry import load_registry

    classifier = MovementClassifier(
        ModelConfig(seed=5, max_iter=80),
        label_space=load_registry().keys(),
        feature_names=matrix.feature_names,
        feature_space=matrix.feature_space,
    )
    train_rows = matrix.subset("train")
    return classifier.fit(train_rows.X, train_rows.labels)


# --- feature matrix ------------------------------------------------------------


def test_matrix_loads_with_metadata(processed, matrix):
    assert matrix.size == 32
    assert matrix.dimension == len(matrix.feature_names)
    assert matrix.labels_present == sorted(LABELS)
    assert set(matrix.splits_present) == {"train", "val", "test"}
    assert matrix.is_fixture_data is True
    assert matrix.leakage_report == []
    assert matrix.report["thresholdsValidated"] is False


def test_matrix_subset_keeps_metadata_in_step(matrix):
    train = matrix.subset("train")
    assert train.size == int((matrix.splits == "train").sum())
    assert train.labels.shape == (train.size,)
    assert train.feature_names == matrix.feature_names
    assert train.is_fixture_data == matrix.is_fixture_data


def test_matrix_rejects_unknown_split(matrix):
    with pytest.raises(DatasetError, match="split 'holdout' has no rows"):
        matrix.subset("holdout")


def test_matrix_detects_leakage(matrix):
    leaked = matrix.select(np.arange(matrix.size))
    leaked.splits = leaked.splits.copy()
    subject = str(leaked.subjects[0])
    # Move exactly one clip of that subject into a different split — moving all
    # of them would keep the subject isolated and prove nothing.
    for i in range(leaked.size):
        if str(leaked.subjects[i]) == subject:
            leaked.splits[i] = "val" if leaked.splits[i] != "val" else "test"
            break
    assert leaked.leakage_report == [subject]
    assert matrix.leakage_report == []


def test_matrix_rejects_shape_mismatch(tmp_path):
    path = tmp_path / "features.npz"
    np.savez_compressed(
        path,
        X=np.zeros((4, 3), dtype=np.float32),
        labels=np.asarray(["a", "b"]),
        splits=np.asarray(["train", "train"]),
        subjects=np.asarray(["s1", "s1"]),
        clipIds=np.asarray(["c1", "c2"]),
        featureNames=np.asarray(["f1", "f2", "f3"]),
    )
    with pytest.raises(DatasetError, match="labels has 2 entries"):
        FeatureMatrix.load(path)


# --- model --------------------------------------------------------------------


def test_model_config_validation():
    with pytest.raises(ModelError, match="kind"):
        ModelConfig(kind="transformer")
    with pytest.raises(ModelError, match="learning_rate"):
        ModelConfig(learning_rate=0.0)
    assert ModelConfig.from_dict({"kind": "random_forest", "bogus": 1}).kind == "random_forest"


def test_fit_requires_two_classes(matrix):
    from exercises.registry import load_registry

    rows = matrix.subset("train")
    classifier = MovementClassifier(
        ModelConfig(seed=1),
        label_space=load_registry().keys(),
        feature_names=matrix.feature_names,
    )
    with pytest.raises(ModelError, match="single class"):
        classifier.fit(rows.X, np.asarray(["chin_tucks"] * rows.size))


def test_fit_rejects_labels_outside_label_space(matrix):
    from exercises.registry import load_registry

    rows = matrix.subset("train")
    classifier = MovementClassifier(
        ModelConfig(seed=1),
        label_space=["chin_tucks"],
        feature_names=matrix.feature_names,
    )
    with pytest.raises(ModelError, match="not in label_space"):
        classifier.fit(rows.X, rows.labels)


def test_fit_rejects_wrong_feature_count(matrix):
    from exercises.registry import load_registry

    rows = matrix.subset("train")
    classifier = MovementClassifier(
        ModelConfig(seed=1),
        label_space=load_registry().keys(),
        feature_names=matrix.feature_names[:-1],
    )
    with pytest.raises(ModelError, match="columns"):
        classifier.fit(rows.X, rows.labels)


def test_predict_proba_is_aligned_to_label_space(fitted, matrix):
    rows = matrix.subset("test")
    probabilities = fitted.predict_proba(rows.X)

    assert probabilities.shape == (rows.size, len(fitted.label_space))
    np.testing.assert_allclose(probabilities.sum(axis=1), 1.0, atol=1e-6)
    # Every catalog label has a column, even the ones absent from training.
    assert fitted.label_space == sorted(fitted.label_space)
    missing = set(fitted.label_space) - set(fitted.classes_)
    if missing:
        for label in missing:
            column = fitted.label_space.index(label)
            assert np.all(probabilities[:, column] == 0.0)


def test_predict_before_fit_raises(matrix):
    classifier = MovementClassifier(label_space=LABELS, feature_names=matrix.feature_names)
    with pytest.raises(ModelError, match="not been fitted"):
        classifier.predict(matrix.X)


def test_confidence_equals_max_probability(fitted, matrix):
    rows = matrix.subset("test")
    labels, scores = fitted.predict_with_confidence(rows.X)
    probabilities = fitted.predict_proba(rows.X)

    np.testing.assert_allclose(scores, probabilities.max(axis=1), atol=1e-9)
    for index, label in enumerate(labels):
        assert probabilities[index, fitted.label_space.index(label)] == pytest.approx(
            scores[index], abs=1e-9
        )


# --- evaluation ----------------------------------------------------------------


def test_evaluate_split_reports_every_metric(fitted, matrix):
    evaluation = evaluate_split(fitted, matrix, "test")

    assert evaluation.sample_count == int((matrix.splits == "test").sum())
    assert evaluation.accuracy is not None
    assert 0.0 <= evaluation.accuracy <= 100.0
    assert evaluation.macro_f1 is not None
    assert evaluation.weighted_f1 is not None
    assert evaluation.coverage == 1.0
    assert evaluation.rejected == 0
    assert evaluation.selective_accuracy == evaluation.accuracy
    assert evaluation.is_fixture_data is True
    assert evaluation.report, "a textual classification_report must be produced"


def test_evaluate_split_with_rejection(fitted, matrix):
    rows = matrix.subset("test")
    _, scores = fitted.predict_with_confidence(rows.X)
    # A threshold above every observed confidence rejects everything.
    evaluation = evaluate_split(fitted, matrix, "test", threshold=1.1)

    assert evaluation.coverage == 0.0
    assert evaluation.rejected == rows.size
    assert evaluation.selective_accuracy is None
    # Rejection counts as an error — accuracy is never flattered by refusing.
    assert evaluation.accuracy == 0.0


def test_evaluate_dataset_scores_present_splits(fitted, matrix):
    results = evaluate_dataset(fitted, matrix, threshold=0.0)
    assert set(results) == {"train", "val", "test"}
    assert all(e.accuracy is not None for e in results.values())


def test_empty_evaluation_reports_none_not_zero():
    """No samples means no score — never a confident-looking 0."""
    evaluation = SplitEvaluation(
        split="ghost",
        sample_count=0,
        accuracy=None,
        macro_f1=None,
        weighted_f1=None,
        coverage=0.0,
        rejected=0,
        selective_accuracy=None,
    )
    assert evaluation.accuracy is None
    assert evaluation.as_dict()["accuracy"] is None


# --- threshold tuning ----------------------------------------------------------


def test_tune_threshold_prefers_coverage_ties():
    predicted = np.asarray(["a", "a", "b", "b"])
    y_true = np.asarray(["a", "a", "b", "b"])
    # Perfect at every threshold: the lowest one wins because it keeps coverage.
    scores = np.asarray([0.9, 0.8, 0.95, 0.85])
    assert tune_threshold(predicted, scores, y_true, min_coverage=0.5, candidates=11) == 0.0


def test_tune_threshold_respects_coverage_floor():
    predicted = np.asarray(["a", "a", "a", "b"])
    y_true = np.asarray(["a", "a", "b", "b"])
    # Rejecting the two mistakes is perfect but keeps only 50 %.
    scores = np.asarray([0.9, 0.9, 0.4, 0.4])
    threshold = tune_threshold(
        predicted, scores, y_true, min_coverage=0.9, candidates=11
    )
    assert threshold == 0.0


def test_tune_threshold_empty_input_returns_zero():
    assert tune_threshold(np.asarray([]), np.asarray([]), np.asarray([])) == 0.0


# --- export / import -----------------------------------------------------------


def test_export_and_load_round_trip(processed, matrix, fitted, tmp_path):
    metrics = {"test": evaluate_split(fitted, matrix, "test").as_dict()}
    info = export_bundle(
        fitted,
        output_dir=tmp_path / "bundle",
        model_version="test-1",
        metrics=metrics,
        is_fixture_data=True,
        notes="unit test",
    )

    assert info.sha256 and len(info.sha256) == 64
    assert info.thresholds_validated is False
    assert find_bundle(tmp_path / "bundle") == tmp_path / "bundle" / "bundle.json"

    payload = json.loads(info.path.read_text(encoding="utf-8"))
    assert payload["isFixtureData"] is True
    assert payload["thresholdsValidated"] is False
    assert payload["clinicalValidationStatus"] == "not_validated"
    assert payload["labelSpace"] == sorted(payload["labelSpace"])
    assert payload["featureNames"] == matrix.feature_names
    assert payload["metrics"]["test"]["accuracy"] == metrics["test"]["accuracy"]

    restored = load_bundle(tmp_path / "bundle")
    original, _ = fitted.predict_with_confidence(matrix.subset("test").X)
    again, _ = restored.predict_with_confidence(matrix.subset("test").X)
    np.testing.assert_array_equal(original, again)
    assert restored.label_space == fitted.label_space
    assert restored.feature_names == fitted.feature_names


def test_load_rejects_a_tampered_estimator(processed, matrix, fitted, tmp_path):
    info = export_bundle(
        fitted, output_dir=tmp_path / "bundle", model_version="test-2"
    )
    estimator = info.path.parent / "model.joblib"
    estimator.write_bytes(estimator.read_bytes() + b"corrupted")

    with pytest.raises(BundleError, match="SHA-256 mismatch"):
        load_bundle(tmp_path / "bundle")


def test_load_rejects_unsupported_schema(processed, matrix, fitted, tmp_path):
    info = export_bundle(
        fitted, output_dir=tmp_path / "bundle", model_version="test-3"
    )
    payload = json.loads(info.path.read_text(encoding="utf-8"))
    payload["schemaVersion"] = 99
    info.path.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(BundleError, match="schemaVersion"):
        load_bundle(tmp_path / "bundle")


def test_export_refuses_an_unfitted_model(tmp_path):
    with pytest.raises(BundleError, match="unfitted"):
        export_bundle(
            MovementClassifier(label_space=LABELS), output_dir=tmp_path, model_version="x"
        )


def test_find_bundle_returns_none_when_absent(tmp_path):
    assert find_bundle(tmp_path / "nothing") is None


# --- training ------------------------------------------------------------------


def test_train_end_to_end(processed, tmp_path):
    config = TrainConfig(
        data_path=processed.feature_path,
        output_dir=tmp_path / "model",
        model=ModelConfig(seed=4, max_iter=60),
        model_version="unit-1",
        notes="unit test",
    )
    report = train(config)

    assert isinstance(report, TrainingReport)
    assert report.clip_count == 32
    assert report.is_fixture_data is True
    assert report.thresholds_validated is False
    assert report.clinical_validation_status == "not_validated"
    assert report.leakage == []
    assert set(report.metrics) == {"train", "val", "test"}
    assert all(m["accuracy"] is not None for m in report.metrics.values())
    assert report.model_config["kind"] == "hist_gradient_boosting"

    assert any("synthetic fixture data" in w for w in report.warnings)
    saved = tmp_path / "model" / "training_report.json"
    assert saved.exists()
    reloaded = json.loads(saved.read_text(encoding="utf-8"))
    assert reloaded["modelVersion"] == "unit-1"
    assert reloaded["thresholdsValidated"] is False


def test_train_is_reproducible(processed, tmp_path):
    def run(tag):
        return train(
            TrainConfig(
                data_path=processed.feature_path,
                output_dir=tmp_path / tag,
                model=ModelConfig(seed=77, max_iter=40),
                model_version=tag,
                skip_export=True,
            )
        )

    first = run("a")
    second = run("b")
    assert first.metrics == second.metrics
    assert first.fit["classes_fitted"] == second.fit["classes_fitted"]


def test_train_aborts_on_leakage(processed, tmp_path):
    matrix = FeatureMatrix.load(processed.feature_path)
    leaked = matrix.select(np.arange(matrix.size))
    leaked.splits = leaked.splits.copy()
    leaked.splits[0] = "test" if leaked.splits[0] != "test" else "val"

    path = tmp_path / "leaked.npz"
    np.savez_compressed(
        path,
        X=leaked.X,
        labels=leaked.labels,
        splits=leaked.splits,
        subjects=leaked.subjects,
        clipIds=leaked.clip_ids,
        featureNames=np.asarray(leaked.feature_names),
        featureSpace=json.dumps(leaked.feature_space),
    )

    with pytest.raises(TrainError, match="leakage"):
        train(TrainConfig(data_path=path, output_dir=tmp_path / "model"))


def test_train_rejects_unknown_dataset_labels(processed, tmp_path):
    matrix = FeatureMatrix.load(processed.feature_path)
    corrupted = matrix.select(np.arange(matrix.size))
    labels = corrupted.labels.copy()
    labels[0] = "backflip"
    corrupted.labels = labels

    path = tmp_path / "bad_labels.npz"
    np.savez_compressed(
        path,
        X=corrupted.X,
        labels=corrupted.labels,
        splits=corrupted.splits,
        subjects=corrupted.subjects,
        clipIds=corrupted.clip_ids,
        featureNames=np.asarray(corrupted.feature_names),
        featureSpace=json.dumps(corrupted.feature_space),
    )
    with pytest.raises(TrainError, match="not in the exercise catalog"):
        train(TrainConfig(data_path=path, output_dir=tmp_path / "model"))


def test_train_applies_augmentation_to_training_rows_only(processed, tmp_path):
    from preprocessing.augment import AugmentConfig

    config = TrainConfig(
        data_path=processed.feature_path,
        output_dir=tmp_path / "model",
        model=ModelConfig(seed=2, max_iter=40),
        model_version="aug-1",
        augment=AugmentConfig(copies=1, seed=4),
        skip_export=True,
    )
    report = train(config)

    assert report.augmentation is not None
    assert report.augmentation["applied"] == report.augmentation["baseRows"]
    assert report.augmentation["baseRows"] == int(
        (np.load(processed.feature_path)["splits"] == "train").sum()
    )
    # Metrics are still computed on the untouched val/test rows.
    assert report.metrics["test"]["sample_count"] == int(
        (np.load(processed.feature_path)["splits"] == "test").sum()
    )


def test_train_can_tune_the_threshold(processed, tmp_path):
    config = TrainConfig(
        data_path=processed.feature_path,
        output_dir=tmp_path / "model",
        model=ModelConfig(seed=3, max_iter=40),
        model_version="tune-1",
        tune_threshold=True,
        min_coverage=0.5,
        skip_export=True,
    )
    report = train(config)
    assert report.threshold_tuned is True
    assert 0.0 <= report.confidence_threshold <= 1.0


def test_train_without_validation_split_warns(processed, tmp_path):
    matrix = FeatureMatrix.load(processed.feature_path)
    # Collapse val rows into train so there is no validation split to tune on.
    splits = matrix.splits.copy()
    splits[splits == "val"] = "train"
    path = tmp_path / "no_val.npz"
    np.savez_compressed(
        path,
        X=matrix.X,
        labels=matrix.labels,
        splits=splits,
        subjects=matrix.subjects,
        clipIds=matrix.clip_ids,
        featureNames=np.asarray(matrix.feature_names),
        featureSpace=json.dumps(matrix.feature_space),
    )

    report = train(
        TrainConfig(
            data_path=path,
            output_dir=tmp_path / "model",
            model=ModelConfig(seed=3, max_iter=30),
            tune_threshold=True,
            skip_export=True,
        )
    )
    assert report.threshold_tuned is False
    assert any("no validation split" in w for w in report.warnings)


def test_train_rejects_a_bad_threshold():
    with pytest.raises(TrainError, match="confidence_threshold"):
        TrainConfig(data_path=Path("x.npz"), confidence_threshold=2.0)
    with pytest.raises(TrainError, match="augment"):
        TrainConfig(data_path=Path("x.npz"), augment=3)


def test_random_forest_backend_trains(processed, tmp_path):
    report = train(
        TrainConfig(
            data_path=processed.feature_path,
            output_dir=tmp_path / "model",
            model=ModelConfig(kind="random_forest", seed=9, n_estimators=40),
            model_version="rf-1",
            skip_export=True,
        )
    )
    assert report.model_config["kind"] == "random_forest"
    assert report.metrics["test"]["accuracy"] is not None


# --- engine consumption (Stage 5.8) --------------------------------------------


def test_classifier_is_absent_when_not_configured():
    from inference.classifier import ClassifierError, load_model

    assert load_model() is None
    assert load_model(required=False) is None
    with pytest.raises(ClassifierError, match="no movement classifier"):
        load_model(required=True)


def test_classify_sequence_returns_none_without_a_model():
    from inference.classifier import classify_sequence
    from preprocessing.sequence import SequenceData

    data = SequenceData(
        landmarks=np.zeros((4, 33, 3), dtype=np.float32),
        visibility=np.zeros((4, 33), dtype=np.float32),
    )
    assert classify_sequence(data) is None


def test_classify_sequence_uses_a_loaded_bundle(processed, matrix, fitted, tmp_path):
    from inference.classifier import classify_sequence, load_model
    from preprocessing.sequence import load_sequence

    export_bundle(
        fitted, output_dir=tmp_path / "bundle", model_version="engine-1"
    )
    classifier = load_model(tmp_path / "bundle", required=True)
    assert classifier is not None

    clip_id = str(np.load(processed.feature_path)["clipIds"][0])
    sequence = load_sequence(Path(processed.manifest.root) / "sequences" / f"{clip_id}.npz")
    prediction = classify_sequence(sequence, classifier=classifier, threshold=0.0)

    assert prediction is not None
    assert prediction.label in classifier.label_space
    assert 0.0 <= prediction.confidence <= 1.0
    assert prediction.model_version == "engine-1"
    assert prediction.accepted is True
    payload = prediction.as_dict()
    assert set(payload) >= {"label", "confidence", "accepted", "modelVersion"}


def test_classify_sequence_rejects_low_confidence(processed, matrix, fitted, tmp_path):
    from inference.classifier import classify_sequence
    from preprocessing.sequence import load_sequence

    export_bundle(fitted, output_dir=tmp_path / "bundle", model_version="engine-2")
    classifier = load_bundle(tmp_path / "bundle")

    clip_id = str(np.load(processed.feature_path)["clipIds"][0])
    sequence = load_sequence(Path(processed.manifest.root) / "sequences" / f"{clip_id}.npz")
    prediction = classify_sequence(sequence, classifier=classifier, threshold=1.1)

    assert prediction is not None
    assert prediction.accepted is False
