"""Evaluation metrics — including the refusal to score an empty set."""

import hashlib
import json

import pytest

from evaluation.metrics import (
    ModelRegistry,
    evaluate_labels,
    fingerprint_model,
    sha256_file,
    summarize_latencies,
)


# --- latency -------------------------------------------------------------------


def test_empty_latency_set_is_all_zero_not_a_crash():
    summary = summarize_latencies([])
    assert summary.count == 0
    assert summary.mean_ms == summary.p50_ms == summary.p95_ms == summary.max_ms == 0.0


def test_latency_percentiles_use_nearest_rank():
    summary = summarize_latencies([10, 20, 30, 40, 50, 60, 70, 80, 90, 100])
    assert summary.count == 10
    assert summary.p50_ms == 50.0
    assert summary.p95_ms == 100.0
    assert summary.max_ms == 100.0
    assert summary.mean_ms == pytest.approx(55.0)


def test_latency_summary_rounds():
    summary = summarize_latencies([1.23456, 2.34567])
    assert summary.mean_ms == round((1.23456 + 2.34567) / 2, 3)


# --- label agreement -----------------------------------------------------------


def test_no_labels_means_no_score():
    result = evaluate_labels([], [])
    assert result.accuracy is None
    assert result.macro_f1 is None
    assert result.matrix == []
    assert result.sample_count == 0


def test_perfect_agreement():
    labels = ["CORRECT", "INCORRECT", "UNCERTAIN"]
    result = evaluate_labels(labels, labels, labels=labels)
    assert result.accuracy == 100.0
    assert result.macro_f1 == pytest.approx(1.0)
    assert result.sample_count == 3
    # Diagonal of the confusion matrix holds every observation.
    assert [result.matrix[i][i] for i in range(3)] == [1, 1, 1]


def test_disagreement_is_counted_not_hidden():
    truth = ["CORRECT", "CORRECT", "INCORRECT", "UNCERTAIN"]
    predicted = ["CORRECT", "INCORRECT", "INCORRECT", "UNCERTAIN"]
    result = evaluate_labels(truth, predicted)
    assert result.accuracy == 75.0
    assert result.labels == ["CORRECT", "INCORRECT", "UNCERTAIN"]
    # CORRECT row: one correct, one mistaken for INCORRECT.
    correct_row = result.matrix[0]
    assert correct_row[0] == 1
    assert correct_row[1] == 1
    assert result.per_label["CORRECT"]["support"] == 2.0
    assert result.per_label["CORRECT"]["recall"] == pytest.approx(0.5)


def test_mixed_labels_are_discovered_when_not_supplied():
    result = evaluate_labels(["CORRECT", "UNCERTAIN"], ["CORRECT", "CORRECT"])
    assert set(result.labels) == {"CORRECT", "UNCERTAIN"}


def test_mismatched_lengths_are_an_error():
    with pytest.raises(ValueError, match="differ in length"):
        evaluate_labels(["CORRECT"], ["CORRECT", "INCORRECT"])


def test_report_is_rendered_for_human_review():
    result = evaluate_labels(["CORRECT", "INCORRECT"], ["CORRECT", "CORRECT"])
    assert "precision" in result.report


# --- provenance ----------------------------------------------------------------


def test_sha256_matches_the_standard_digest(tmp_path):
    path = tmp_path / "bundle.task"
    path.write_bytes(b"pose bundle contents")
    expected = hashlib.sha256(b"pose bundle contents").hexdigest()
    assert sha256_file(path) == expected


def test_fingerprint_requires_the_file_to_exist(tmp_path):
    with pytest.raises(FileNotFoundError):
        fingerprint_model(tmp_path / "missing.task", "full", "v1")


def test_fingerprint_records_variant_and_version(tmp_path):
    path = tmp_path / "pose_landmarker_full.task"
    path.write_bytes(b"\x00" * 1024)
    fp = fingerprint_model(path, "full", "pose-landmarker-full-0.1.0", "mediapipe")
    assert fp.size_bytes == 1024
    assert fp.variant == "full"
    assert fp.model_version == "pose-landmarker-full-0.1.0"
    assert len(fp.sha256) == 64


def test_registry_records_once_per_hash(tmp_path):
    path = tmp_path / "bundle.task"
    path.write_bytes(b"v1 payload")
    registry = ModelRegistry(tmp_path / "registry.json")
    fp = fingerprint_model(path, "full", "v1")

    registry.record(fp, notes="first deployment")
    registry.record(fp, notes="duplicate attempt")

    data = json.loads((tmp_path / "registry.json").read_text(encoding="utf-8"))
    assert len(data["entries"]) == 1
    assert data["entries"][0]["notes"] == "first deployment"
    assert data["entries"][0]["thresholdsValidated"] is False
    assert data["entries"][0]["recordedAt"]


def test_registry_distinguishes_different_bundles(tmp_path):
    registry = ModelRegistry(tmp_path / "registry.json")
    first = tmp_path / "a.task"
    second = tmp_path / "b.task"
    first.write_bytes(b"variant A")
    second.write_bytes(b"variant B")
    registry.record(fingerprint_model(first, "lite", "v1"))
    registry.record(fingerprint_model(second, "heavy", "v2"))
    data = registry.load()
    assert len(data["entries"]) == 2
    assert {e["variant"] for e in data["entries"]} == {"lite", "heavy"}


def test_registry_survives_a_corrupt_file(tmp_path):
    path = tmp_path / "registry.json"
    path.write_text("{not json", encoding="utf-8")
    assert ModelRegistry(path).load() == {"entries": []}
